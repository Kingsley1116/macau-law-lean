"""Check the heading at the Gazette link, retaining the original URL on repair."""

import html
import re
from datetime import date
from functools import lru_cache
from urllib.parse import unquote, urldefrag

from harvest import norm
from parse import NATIONAL, ORDINANCES, TOP, named_sections, ordinance, source, tidy


def headings(s, notices=False):
    for m in re.finditer(r"<h([123])\b[^>]*>(.*?)</h\1>", s, re.I | re.S):
        if m[1] == "3" and not (
            notices and re.match(r"\s*<a\b[^>]*\bname\s*=", m[2], re.I)
        ):
            continue
        label = tidy(html.unescape(re.sub(r"<[^>]*>", " ", m[2])))
        if label:
            yield m.start(), m.end(), label, norm(label)


@lru_cache(maxsize=32)
def index(base, lang):
    s, anchors = source(base, lang)
    positions = sorted((i, a) for a, places in anchors.items() for i in places)
    return anchors, positions, list(headings(s, named_sections(base)))


@lru_cache(maxsize=64)
def published(url, lang):
    """Read only the dated metadata box of the selected instrument."""
    base, frag = urldefrag(url)
    if base.lower().endswith(".pdf"):
        return ""
    s, anchors = source(base, lang)
    if frag:
        locs = anchors.get(unquote(frag), [])
        if len(locs) != 1:
            return ""
        start = locs[0]
    elif top := TOP.search(s):
        start = top.end()
    else:
        return ""
    end = min(len(s), start + 2600)
    if adjacent := TOP.search(s, start, end):
        end = adjacent.start()
    text = tidy(html.unescape(re.sub("<[^>]*>", " ", s[start:end])))
    m = re.search(
        r"(?:刊登日期|Publicado em)\s*[:：]\s*(\d{4})\.(\d{1,2})\.(\d{1,2})\b",
        text,
        re.I,
    )
    if not m:
        return ""
    try:
        return date(*map(int, m.groups())).isoformat()
    except ValueError:
        return ""


def inspect(url, lang, title, issue=""):
    """Retain both the original destination and the reason for a rejection."""
    decision, dest, label = heading_target(url, lang, title)
    expected = re.search(r"\d{4}/\d{2}/\d{2}", issue)
    if dest and expected and (actual := published(dest, lang)):
        if actual != expected[0].replace("/", "-"):
            return "wrong-date", "", actual
    return decision, dest, label


def heading_target(url, lang, title):
    """Return decision, usable URL (empty on conflict), and observed heading."""
    base, frag = urldefrag(url)
    if base.lower().endswith(".pdf"):
        return "pdf", url, ""
    if url in ORDINANCES:
        if any(h[3] == norm(title) for h in headings(ordinance(url, lang))):
            return "matched", url, title
        return "invalid-fragment", "", ""
    anchors, positions, labels = index(base, lang)
    # The Portuguese index shortens the region's name in four annex titles.
    # On this page #5 is the Aviso's ficha, whereas annex 5 is headed #A5.
    if frag and lang == "pt" and NATIONAL.search(base):
        title = re.sub(r"\bRAEM\b", "Região Administrativa Especial de Macau", title)
    key = norm(title)
    frag = unquote(frag)
    start = anchors.get(frag, []) if frag else [0]
    selected = []
    shared = False
    if not frag:
        boxes = TOP.finditer(source(base, lang)[0])
        shared = next(boxes, None) is not None and next(boxes, None) is not None
    if len(start) == 1:
        end = next((i for i, a in positions if i > start[0]), None) if frag else None
        selected = [
            h for h in labels if h[1] > start[0] and (end is None or h[0] < end)
        ]
        if not shared:
            for j, hit in enumerate(selected):
                if hit[3] == key:
                    if frag:
                        for h in selected[:j]:
                            if re.search(r"\d", h[3]):
                                return "invalid-fragment", "", h[2]
                    return "matched", url, title
    exact = [h for h in labels if h[3] == key]
    if (frag or shared) and len(exact) == 1:
        # Only switch to a unique named section on the very same page.
        marker = next((a for i, a in reversed(positions) if i < exact[0][1]), None)
        if marker and len(anchors[marker]) == 1 and re.fullmatch(r"[\w.-]+", marker):
            # A preceding decree is not an anchor for a later ordinance.
            earlier = [h for h in labels if anchors[marker][0] < h[1] <= exact[0][0]]
            if any(re.search(r"\d", h[3]) for h in earlier):
                return "invalid-fragment", "", earlier[0][2]
            return "heading", base + "#" + marker, selected[0][2] if selected else ""
    if shared:
        return "shared-page", "", ""
    if len(start) != 1:
        return "invalid-fragment", "", ""
    # An explicit conflict is stronger than failure to recognise a heading.
    # Do not silently reuse the text of the preceding instrument.
    mask = lambda s: re.sub(r"[0-9]+", "#", s)
    for _, _, label, k in selected:
        if key and key != k and mask(key) == mask(k) and re.search(r"[0-9]", k):
            return "wrong-number", "", label
    if (
        lang == "pt"
        and "_cn.asp" in base.lower()
        and any(re.search(r"[\u3400-\u9fff]", k) for _, _, _, k in selected)
    ):
        return "wrong-language", "", selected[-1][2]
    return "unconfirmed", url, ""


def check_row(r):
    if r["state"] != "stored":
        return False
    reason, dest, label = inspect(
        r["source"], r["lang"], r["title"], r.get("issue", "")
    )
    if dest == r["source"]:
        return False
    if "listed_source" not in r:
        r.update(listed_source=r["source"], observed=label, issue_problem=reason)
    r.update(source=dest, state="stored" if dest else "unresolved")
    if dest:
        r.update(via="heading")
    return True
