"""Resolve item-level PDF icons on historical issue pages without guessing URLs."""

import re
from collections import defaultdict
from functools import lru_cache
from urllib.parse import urljoin
from lxml import html

from catalogue import short_title
from harvest import file, key, norm, safe
from parse import source


def pdf_url(base, href):
    url = (
        urljoin(base, href.strip())
        .replace("http://images.bo.dsaj.gov.mo/", "https://images.bo.dsaj.gov.mo/")
        .replace("images.bo.dsaj.gov.mo//", "images.bo.dsaj.gov.mo/")
    )
    return url if safe(url) and url.lower().endswith(".pdf") else ""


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
            name = short_title(parent.text_content())
            if name and re.search(r"\d", name) and len(name) < 160:
                targets[norm(name)].add(url)
            break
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
    url = cn["source"]
    if not url.lower().endswith(".pdf") or url != pt["source"]:
        return ""
    dates = [re.search(r"\d{4}/\d\d/\d\d", r["issue"]) for r in (cn, pt)]
    if not all(dates) or dates[0][0] != dates[1][0]:
        return ""
    # Match a complete printed serial including letters and slash groups.
    serials = [
        re.search(r"\d+[A-Za-z0-9/-]*", short_title(r["title"])) for r in (cn, pt)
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
    return aliases
