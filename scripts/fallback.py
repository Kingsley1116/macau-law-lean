"""For unmatched titles only, follow the listing's official document selector.

Run AFTER catalogue.py so there is one client for www.bo.dsaj.gov.mo.
Keep the official fragment, including where several instruments share one URL.
"""

import json
import re
import sys
import time
from pathlib import Path
from functools import lru_cache
from urllib.parse import urljoin, urlsplit, urldefrag

import requests
import harvest
from catalogue import ROOT, entries
from harvest import LIST, clean, fetch, safe, links, norm, file
from parse import extract_section, source
from lxml import html
from legacy import linked_pdf, short_title
from pdf_sources import original
from targets import check_row, inspect, index, published


def redirect(session, lang, key):
    url = f"{ROOT}/{lang}/bo/a/link/{key}"
    for _ in range(6):
        with session.get(url, timeout=35, allow_redirects=False, stream=True) as r:
            dest = clean(urljoin(url, r.headers.get("Location", "")))
            if not r.is_redirect:
                return ""
        if safe(dest):
            return dest
        if urlsplit(dest).netloc != "bo.dsaj.gov.mo" or not dest.startswith(
            "https://bo.dsaj.gov.mo/isapi/"
        ):
            return ""
        url = dest
    return ""


def counterparts(paths):
    available = {}
    for p in paths:
        if not p.name[2:].isdigit():
            continue
        for r in json.loads(p.read_text()):
            if (
                r["id"].isdigit()
                and r["state"] == "stored"
                and not r["source"].lower().endswith(".pdf")
            ):
                available[r["id"], r["lang"]] = r["source"]
    return available


@lru_cache(maxsize=16)
def other_language(base, lang):
    """Only follow the explicit language link on the paired official page."""
    content, _ = source(base, lang)
    names = {"cn": {"portugues", "葡文版本"}, "pt": {"中文", "中文版", "versaochinesa"}}
    urls = set()
    for link in html.fromstring(content).xpath("//a[@href]"):
        if norm(link.text_content()) not in names[lang]:
            continue
        target = clean(urljoin(base, link.get("href").strip()))
        if (
            safe(target)
            and urldefrag(target).url != base
            and urlsplit(target).path.endswith(".asp")
        ):
            urls.add(urldefrag(target).url)
    return next(iter(urls)) if len(urls) == 1 else ""


@lru_cache(maxsize=16)
def issue_links(base, lang):
    return links(base, lang) if base and file(base).exists() else {}


def by_abstract(base, content, title, summary):
    """Two homonymous corrections may have different full catalogue summaries."""
    name, whole = norm(title), norm(summary)
    body = whole.removeprefix(name)
    if not name or not whole.startswith(name) or len(body) < 10:
        return ""
    candidates = set()
    for anchor in html.fromstring(content).xpath("//a[@href]"):
        if norm(anchor.text_content()) != name:
            continue
        url = clean(urljoin(base, anchor.get("href").strip()))
        if not safe(url) or url == base:
            continue
        # Some indices include the title in the sentence, others repeat it.
        for parent in anchor.iterancestors():
            if parent.tag not in ("li", "p"):
                continue
            if norm(parent.text_content()) in (body, whole):
                candidates.add(url)
            break
    return next(iter(candidates)) if len(candidates) == 1 else ""


def supplement_notice(r, pt):
    """Confirm a Chinese notice filed under the office, not the notice title."""
    frag = r.get("issue_fragment", "")
    if not (
        r.get("issue_problem") == "wrong-date"
        and not r["source"]
        and r["lang"] == "cn"
        and pt["lang"] == "pt"
        and pt["state"] == "stored"
        and pt["id"] == r["id"]
        and pt["url"] == r["url"].replace("_cn.asp", ".asp")
        and re.fullmatch(r"sup\d*", frag)
        and pt.get("issue_fragment") == frag
    ):
        return ""
    date = re.search(r"\d{4}/\d{2}/\d{2}", r["issue"])
    if not date or date[0] not in pt["issue"]:
        return ""
    y, m, d = map(int, date[0].split("/"))
    s, anchors = source(r["url"], "cn")
    cuts = [a for a in anchors if re.fullmatch(r"sup\d*", a)]
    section, error = extract_section(s, anchors, frag, cuts)
    if error:
        return ""
    tree = html.fromstring(section)
    dates = re.findall(r"刊登日期[：:]\s*(\d+年\d+月\d+日)", tree.text_content())
    if dates != [f"{y}年{m}月{d}日"]:
        return ""
    name, summary = norm(r["title"]), norm(r["summary"])
    body = summary.removeprefix(name)
    if not name or body == summary or len(body) < 15:
        return ""
    matches = [a for a in tree.xpath("//ul/li") if norm(a.text_content()) == body]
    if len(matches) != 1:
        return ""
    item = matches[0]
    office = item.getparent().getprevious()
    if (
        office is None
        or office.tag != "p"
        or norm(office.text_content()) != name + "佈告"
    ):
        return ""
    links = item.xpath(".//a[@href]") + office.xpath(".//a[@href]")
    if len(links) != 1:
        return ""
    url = clean(urljoin(r["url"], links[0].get("href").strip()))
    base, marker = urldefrag(pt["source"])
    if not marker or base.lower().endswith(".pdf"):
        return ""
    if url != other_language(base, "pt") + "#" + marker or not fetch(url):
        return ""
    if inspect(url, "cn", r["title"], r["issue"])[1] != url:
        return ""
    return url


def linked_title(r, available):
    """Recheck normalised issue titles, then try the paired language button."""
    title, lang = r["title"], r["lang"]
    if not r.get("listed_source"):
        choices = issue_links(r["url"], lang).get(norm(title), set())
        url = ""
        if len(choices) == 1:
            url = next(iter(choices))
        elif len(choices) > 1:
            url = by_abstract(r["url"], source(r["url"], lang)[0], title, r["summary"])
        if url in choices and fetch(url):
            decision, dest, _ = inspect(url, lang, title, r["issue"])
            if decision == "matched" and (len(choices) == 1 or published(dest, lang)):
                via = "issue" if len(choices) == 1 else "abstract"
                r.update(state="stored", source=dest, via=via)
                return True
    # A generic title can only repair a conflicting link if the other official
    # edition supplies one explicit counterpart with the right publication date.
    generic = not any(c.isdigit() for c in title)
    if generic and r.get("issue_problem") != "wrong-date":
        return False
    other = "pt" if lang == "cn" else "cn"
    paired = available.get((r["id"], other))
    if not paired:
        return False
    base = other_language(urldefrag(paired).url, other)
    if not base or not fetch(base):
        return False
    anchors, positions, labels = index(base, lang)
    hits = [h for h in labels if h[3] == norm(title)]
    if len(hits) != 1:
        return False
    marker = next((a for i, a in reversed(positions) if i < hits[0][1]), None)
    url = base
    if marker:
        if len(anchors[marker]) != 1:
            return False
        url += "#" + marker
    elif len([h for h in labels if any(c.isdigit() for c in h[3])]) > 1:
        return False
    if generic:
        stamp = published(url, lang)
        if not stamp or stamp.replace("-", "/") not in r["issue"]:
            return False
    if inspect(url, lang, title, r["issue"])[0] != "matched":
        return False
    r.update(state="stored", source=url, via="language-link")
    return True


def pdf_only(r):
    url = linked_pdf(r)
    if url and fetch(url):
        r.update(source=url, state="stored", via="issue-pdf")
        return True
    return False


def accept_selector(r, url):
    """Keep the original URL when a selector points at the wrong section."""
    if not url or not fetch(url):
        return False
    reason, dest, label = inspect(url, r["lang"], r["title"], r["issue"])
    if dest and ("issue_problem" not in r or reason in ("matched", "heading")):
        if dest != url and not r.get("listed_source"):
            r.update(listed_source=url, issue_problem=reason, observed=label)
        r.update(source=dest, state="stored", via="redirect")
        return True
    if not dest and not r.get("listed_source"):
        r.update(listed_source=url, issue_problem=reason, observed=label)
        return True
    return False


def repair(watch=False):
    harvest.INTERVAL = 0.45
    todo = Path(".cache/resolved")
    session = requests.Session()
    done = set()
    available = {}
    last = time.monotonic()
    while True:
        pages = {p for p in todo.glob("*") if p.name[2:].isdigit()}
        available.update(counterparts(pages - done))
        for p in sorted(pages - done, key=lambda p: (int(p.name[2:]), p.name[:2])):
            if not p.name[2:].isdigit() or p in done:
                continue
            rows = json.loads(p.read_text())
            changed = False
            for r in rows:
                if not r["id"].isdigit() and r["title"] == r["summary"]:
                    title = short_title(r["title"])
                    if title and title != r["title"]:
                        r["title"] = title
                        changed = True
                if check_row(r):
                    print(
                        "heading",
                        p.name,
                        r["id"],
                        r["issue_problem"],
                        r["source"],
                        flush=True,
                    )
                    changed = True
                if r["state"] == "stored":
                    continue
                if not r["id"].isdigit():
                    changed |= pdf_only(r)
                    continue
                if linked_title(r, available):
                    changed = True
                    continue
                for attempt in range(3):
                    time.sleep(max(0, last + 10.2 - time.monotonic()))
                    last = time.monotonic()
                    try:
                        url = redirect(session, r["lang"], r["id"])
                        print(p.name, r["id"], url, flush=True)
                        changed |= accept_selector(r, url)
                        break
                    except requests.RequestException as e:
                        print(e, flush=True)
                        time.sleep(10 * 2**attempt)
                if r["state"] != "stored":
                    changed |= pdf_only(r)
            if changed:
                save_rows(p, rows)
            done.add(p)
        if (
            not watch
            or (LIST / "complete").exists()
            and len(done) == len(list(LIST.glob("[cp]*[0-9]")))
        ):
            return
        time.sleep(20)


def save_rows(p, rows):
    tmp = p.with_suffix(".repair")
    tmp.write_text(json.dumps(rows, ensure_ascii=False))
    tmp.replace(p)
    (Path(".cache/status") / p.name).unlink(missing_ok=True)
    (Path(".cache/pdf") / p.name).unlink(missing_ok=True)


def paired_original(r, other):
    """Resolve same-title alternatives only with an independent original PDF."""
    if r["state"] != "ambiguous" or other.get("via") != "abstract":
        return ""
    date = re.search(r"\d{4}/\d{2}/\d{2}", r["issue"])
    if (
        not date
        or date[0] not in other["issue"]
        or r["url"].replace("_cn.asp", ".asp")
        != other["url"].replace("_cn.asp", ".asp")
        or r["issue_fragment"] != other["issue_fragment"]
    ):
        return ""
    base, frag = urldefrag(other["source"])
    if frag or base.lower().endswith(".pdf"):
        return ""
    url = other_language(base, other["lang"])
    lang = r["lang"]
    choices = issue_links(r["url"], lang).get(norm(r["title"]), set())
    if not url or url not in choices or not fetch(url):
        return ""
    if inspect(url, lang, r["title"], r["issue"])[0] != "matched" or published(
        url, lang
    ) != date[0].replace("/", "-"):
        return ""
    pdf = original(other)
    return url if pdf and pdf == original(dict(r, source=url, state="stored")) else ""


def reconcile(paths):
    """The other edition may have finished after the first pass."""
    keys = set()
    for p in paths:
        for r in json.loads(p.read_text()):
            if r["id"].isdigit() and r["state"] != "stored":
                keys.add(r["id"])
    if not keys:
        return
    sources = {}
    pending = {}
    for p in sorted(paths):
        rows = json.loads(p.read_text())
        if not any(r["id"] in keys for r in rows):
            continue
        for r, listed in zip(rows, entries(LIST / p.name), strict=True):
            if r["id"] not in keys:
                continue
            assert listed["id"] == r["id"]
            r["issue_fragment"] = urldefrag(listed["url"]).fragment
            if r["state"] == "stored":
                sources[r["id"], r["lang"]] = r
            else:
                pending[p] = rows
    for p, rows in pending.items():
        changed = False
        for r in rows:
            if r["state"] == "stored" or r["id"] not in keys:
                continue
            other = sources.get((r["id"], "pt" if r["lang"] == "cn" else "cn"))
            if not other:
                continue
            if url := supplement_notice(r, other):
                r.update(source=url, state="stored", via="supplement-link")
            elif url := paired_original(r, other):
                r.update(source=url, state="stored", via="paired-pdf")
            else:
                continue
            print(r["via"], p.name, r["id"], url, flush=True)
            changed = True
        if changed:
            save_rows(p, rows)


if __name__ == "__main__":
    repair("--watch" in sys.argv)
    reconcile(list(Path(".cache/resolved").glob("[cp]*[0-9]")))
