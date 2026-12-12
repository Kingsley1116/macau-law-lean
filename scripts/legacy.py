"""Resolve item-level PDF icons on historical issue pages without guessing URLs."""

import re
from collections import defaultdict
from functools import lru_cache
from urllib.parse import urljoin
from lxml import html

from catalogue import short_title
from harvest import file, key, norm, safe
from parse import source
from scan_checks import same_heading


def pdf_url(base, href):
    url = (
        urljoin(base, href.strip())
        .replace("http://images.bo.dsaj.gov.mo/", "https://images.bo.dsaj.gov.mo/")
        .replace("images.bo.dsaj.gov.mo//", "images.bo.dsaj.gov.mo/")
    )
    return url if safe(url) and url.lower().endswith(".pdf") else ""


PRINTED_TITLE = re.compile(
    r"第[0-9][0-9a-zA-Z./-]*號[\u3400-\u9fff]+|.+? n\.[º°o] [0-9][0-9a-zA-Z./-]*"
)


def unlinked_heading(row, icon):
    # Only extend the old rules for an image before the first visible text.
    # An existing HTML title link or an icon in the abstract is out of scope.
    if icon.find(".//img") is None or icon.text_content().strip():
        return False
    seen = False
    # Stop at block boundaries even when a closing tag is missing.
    for part in row.xpath(".//a | .//text() | .//ul | .//ol | .//li | .//p | .//hr"):
        if part is icon:
            seen = True
        elif isinstance(part, str):
            if part.strip():
                return seen
        elif part.tag != "a" or part.text_content().strip():
            return False
    return False


def row_title(row, a):
    text = " ".join(row.text_content().split())
    labels = (" ".join(e.text_content().split()) for e in row.iter("b", "strong"))
    bold = next(labels, "")
    if unlinked_heading(row, a):
        # Sometimes the first bold element wraps only the icon.
        bold = bold or next(filter(None, labels), "")
        # The comma in Despacho, n.º 29/GM/89 belongs to the title.
        if bold.startswith("Despacho, n.") and text.startswith(bold):
            text = text.replace("Despacho, n.", "Despacho n.", 1)
            bold = bold.replace("Despacho, n.", "Despacho n.", 1)
        # A Chinese order can be plain text or span several tags.
        # Require a separator (including the old control character), or
        # a complete bold heading immediately followed by abstract prose.
        order = re.match(r"第[0-9][0-9a-zA-Z./-]*號批示", text.replace("/ ", "/"))
        if order:
            rest = order.string[order.end() :]
            if rest.startswith((" ", "——", "－", "\x19")) or (
                bold == order[0] and rest.startswith(("關於", "訂定", "免除"))
            ):
                return order[0]
    name = short_title(text)
    prefix = short_title(bold)
    # The last digit can fall outside the bold tag (6/SAAEJ/95).
    if name.startswith((prefix + " ", prefix + ". ")) and PRINTED_TITLE.fullmatch(
        prefix
    ):
        return prefix
    return name


def standalone_title(a):
    # Some issues omit the paragraph around an icon and its heading.
    # Require an entire block: image link, bold serial, then abstract list.
    previous = a.getprevious()
    before = previous.tail if previous is not None else a.getparent().text
    label = a.getnext()
    if (
        a.getparent().tag != "div"
        or (previous is not None and previous.tag not in ("p", "ul"))
        or (before or "").strip()
        or a.find("img") is None
        or a.text_content().strip()
        or (a.tail or "").strip()
        or label is None
        or label.tag not in ("b", "strong")
        or len(label)
        or (label.tail or "").strip()
    ):
        return ""
    abstract = label.getnext()
    if (
        abstract is None
        or abstract.tag != "ul"
        or not len(abstract)
        or abstract[0].tag != "li"
        or not abstract[0].text_content().strip()
    ):
        return ""
    title = " ".join(label.text_content().split()).removesuffix(":")
    if re.fullmatch(r"(Despacho|Portaria) n\.[º°o] ?[0-9][0-9a-zA-Z./-]*", title):
        return title
    return ""


def pdf_index(base, s):
    targets = defaultdict(set)
    tree = html.fromstring(s)
    for a in tree.xpath("//a[@href]"):
        url = pdf_url(base, a.get("href"))
        if not url:
            continue
        # Only a PDF attached to the same list item/paragraph as the title.
        # A PDF for the entire issue, a supplement or another entry is unsafe.
        for parent in a.iterancestors():
            if parent.tag not in ("p", "li"):
                continue
            name = row_title(parent, a)
            if name and re.search(r"\d", name) and len(name) < 160:
                targets[norm(name)].add(url)
            break
        else:
            if title := standalone_title(a):
                targets[norm(title)].add(url)
                continue
            # An unmatched closing paragraph tag can leave the complete
            # title and PDF icon alone just before the abstract (Sup. 8/1989).
            label = a.getparent()
            following = label.getnext()
            text = " ".join(label.text_content().split())
            if (
                label.tag in ("b", "strong")
                and text.endswith((":", "："))
                and following is not None
                and following.tag == "ul"
                and len(following)
                and PRINTED_TITLE.fullmatch(text[:-1].strip())
            ):
                targets[norm(text)].add(url)
    return dict(targets)


@lru_cache(maxsize=32)
def issue_pdfs(base, lang):
    if not base or not file(base).exists():
        return {}
    return pdf_index(base, source(base, lang)[0])


def linked_pdf(r):
    title = short_title(r["title"])
    if not re.search(r"\d", title):
        return ""
    choices = issue_pdfs(r["url"], r["lang"]).get(norm(title), set())
    return next(iter(choices)) if len(choices) == 1 else ""


def common_pdf(cn, pt):
    """A local crosswalk requires more than mere proximity on translated lists."""
    if cn["state"] != "stored" or pt["state"] != "stored":
        return ""
    if publication(cn) and publication(pt) and publication(cn) != publication(pt):
        return ""
    url = cn["source"]
    if not url.lower().endswith(".pdf") or url != pt["source"]:
        return ""
    dates = [re.search(r"\d{4}/\d\d/\d\d", r["issue"]) for r in (cn, pt)]
    if not all(dates) or dates[0][0] != dates[1][0]:
        return ""
    # Match a complete printed serial including letters and slash groups.
    serials = [
        re.search(r"\d+[A-Za-z0-9./-]*", short_title(r["title"])) for r in (cn, pt)
    ]
    if not all(serials) or serials[0][0].lower() != serials[1][0].lower():
        return ""
    return "pdf-" + key(url)[:16]


def align(pairs):
    """Replace two local keys only for a one-to-one, dated item PDF match."""
    eligible = defaultdict(list)
    for record, row in pairs.items():
        for lang, r in row.items():
            if r["source"].lower().endswith(".pdf"):
                eligible[r["source"]].append((record, lang))
    aliases = {}
    for items in eligible.values():
        if len(items) != 2 or any(k.isdigit() for k, _ in items):
            continue
        ids = {lang: k for k, lang in items}
        if set(ids) != {"cn", "pt"}:
            continue
        row = {lang: pairs[k][lang] for lang, k in ids.items()}
        record = common_pdf(row["cn"], row["pt"])
        if not record:
            continue
        if record in pairs:
            raise ValueError(("ambiguous PDF identifier", record))
        pairs[record] = row
        for k, _ in items:
            aliases[k] = record
            del pairs[k]
    align_printed(pairs, aliases)
    return aliases


# Local associations for the recurring historical catalogue labels.
# The key includes the full serial, issue URL (including supplement), and date.
TYPES = {
    "批示": "Despacho",
    "訓令": "Portaria",
    "部令": "Portaria",
    "決議": "Resolução",
    "法令": "Decreto-Lei",
    "法律": "Lei",
    "規章": "Regulamento",
    "共和國總統令": "Decreto do Presidente da República",
    "聲明": "Declaração",
    "議定書": "Protocolo",
    "立法性法規": "Diploma Legislativo",
    "省令": "Decreto Provincial",
    "共和國議會決議": "Resolução da Assembleia da República",
    "國令": "Decreto",
    "命令": "Decreto",
}


def publication(r):
    issue = r.get("issue_url", r.get("url", ""))
    base = re.sub(r"_cn(?=\.asp(?:#|$))", "", issue, flags=re.I)
    date = re.search(r"\d{4}/\d\d/\d\d", r.get("issue", ""))
    lang = r.get("lang")
    if not date or lang not in ("cn", "pt"):
        return None
    if not base:
        # The oldest rows concatenate the printed issue number and date,
        # without a hyperlink. Require the whole field, no guessed supplement.
        pattern = r"《公報》第(\d+)期" if lang == "cn" else r"B\.O\. n\.º: (\d+)"
        plain = re.fullmatch(pattern + re.escape(date[0]), r["issue"])
        if not plain or r.get("issue_fragment"):
            return None
        base = "number:" + plain[1]
    elif not safe(base):
        return None
    title = short_title(r.get("title", ""))
    # The two catalogues repeat the Portuguese title and full abstract
    # for unnumbered provincial orders. A date alone cannot identify one.
    if (
        base.startswith("number:")
        and title == "Portaria Provincial (" + date[0].replace("/", ".") + ")"
    ):
        summary = r.get("summary", "")
        if summary.startswith(title + ", ") and summary[len(title) + 2 :].strip():
            return base, "", date[0], "Portaria Provincial", summary
        return None
    if lang in ("cn", "pt") and (
        protocol := re.fullmatch(r"(議定書|Protocolo) (\d+/\d+)", title)
    ):
        if protocol[1] != ("議定書" if lang == "cn" else "Protocolo"):
            return None
        kind, serial = "Protocolo", protocol[2]
    elif lang == "cn":
        m = re.fullmatch(r"第([0-9][0-9a-zA-Z./-]*)號(.+)", title.removesuffix("。"))
        if not m or m[2] not in TYPES:
            return None
        kind, serial = TYPES[m[2]], m[1]
    elif lang == "pt":
        m = re.fullmatch(r"(.+?) n\.[º°o] ([0-9][0-9a-zA-Z./-]*)", title)
        if not m or m[1] not in TYPES.values():
            return None
        kind, serial = m.groups()
    else:
        return None
    return base, r.get("issue_fragment", ""), date[0], kind, serial.upper()


def publication_id(parts):
    import hashlib

    return "print-" + hashlib.sha256("\t".join(parts).encode()).hexdigest()[:16]


def align_printed(pairs, aliases):
    """A one-to-one printed identity never overrides an official identifier."""
    candidates = defaultdict(list)
    for k, row in pairs.items():
        for lang, r in row.items():
            parts = publication(r)
            if parts:
                candidates[parts].append((k, lang))
    for parts, matches in candidates.items():
        if len(matches) != 2 or {lang for _, lang in matches} != {"cn", "pt"}:
            continue
        if any(not k.startswith(lang) for k, lang in matches):
            continue
        entries = {lang: pairs[k][lang] for k, lang in matches}
        documents = {
            r["source"]
            for r in entries.values()
            if r["state"] == "stored" and r["source"].lower().endswith(".pdf")
        }
        if len(documents) > 1 and not same_heading(
            entries["cn"].get("scan"), entries["pt"].get("scan")
        ):
            continue
        paired_id = publication_id(parts)
        if paired_id in pairs:
            raise ValueError(("ambiguous publication", paired_id))
        pairs[paired_id] = entries
        for k, _ in matches:
            aliases[k] = paired_id
            del pairs[k]
