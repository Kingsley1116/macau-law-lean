"""Link the exact issue or supplement for rows lacking an individual source.

The PDF is never treated as an edition or normalised as that document's text.
"""

import json
import re
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urldefrag, urlsplit

from lxml import html
from catalogue import LIST, entries
from harvest import fetch, file, norm
import scan_checks
from legacy import pdf_url
from parse import source
from locations import extract_scan
from pdf_sources import alternative, original

ISSUE = re.compile(r"/bo/(ii?)/(\d{2}|\d{4})/(\d+)/bo(\d+)(?:_cn)?\.asp", re.I)
VOLUME = re.compile(r"bo-(ii?)-(\d+)(?:-(sup\d*))?-(\d{2}|\d{4})\.pdf", re.I)


def select(base, lang, fragment, issue, content, anchors):
    """Require the Gazette's own link, a matching printed issue and the edition path."""
    parts = urlsplit(base)
    m = ISSUE.fullmatch(parts.path)
    if not m or parts.hostname != "bo.dsaj.gov.mo" or parts.query or parts.fragment:
        return ""
    series, year, number, page = m.groups()
    if lang == "cn":
        printed = re.fullmatch(
            r"《公報》第(\d+)期, (?:第([一二])組, )?(?:副(\d*)刊, )?(\d{4}/\d\d/\d\d)",
            issue,
        )
    else:
        printed = re.fullmatch(
            r"B\.O\. n\.º: (\d+), (?:(II?) Série, )?(?:Sup\.(\d*), )?(\d{4}/\d\d/\d\d)",
            issue,
        )
    if not printed:
        return ""
    n, s, sup, day = printed.groups()
    try:
        stamp = date.fromisoformat(day.replace("/", "-"))
    except ValueError:
        return ""
    if not (
        int(n) == int(number) == int(page)
        and year in (str(stamp.year), str(stamp.year - 1900))
    ):
        return ""
    if series.lower() != ("ii" if s in ("二", "II") else "i"):
        return ""
    if fragment != ("sup" + sup if sup is not None else ""):
        return ""
    if fragment and len(anchors.get(fragment, [])) != 1:
        return ""
    candidates = set()
    for href, label in content:
        if norm(label) not in ("全文版本pdf", "versaointegralpdf"):
            continue
        url = pdf_url(base, href)
        if not url:
            continue
        target = urlsplit(url)
        folder, leaf = target.path.rsplit("/", 1)
        if (
            target.netloc != "images.bo.dsaj.gov.mo"
            or folder.lower() != parts.path.lower().rsplit("/", 1)[0]
        ):
            continue
        f = VOLUME.fullmatch(leaf.lower())
        if (
            f
            and f[1] == series.lower()
            and int(f[2]) == int(n)
            and (f[3] or "") == fragment
            and f[4] == year
        ):
            candidates.add(url)
    return next(iter(candidates)) if len(candidates) == 1 else ""


@lru_cache(maxsize=128)
def issue_links(base, lang):
    content, anchors = source(base, lang)
    links = [
        (a.get("href"), a.text_content())
        for a in html.fromstring(content).xpath("//a[@href]")
        if ".pdf" in a.get("href").lower()
    ]
    return links, anchors


def volume(r):
    base = r.get("issue_url", r.get("url", ""))
    if (
        not base
        or (r["state"] == "stored" and not r.get("scan", {}).get("review"))
        or not file(base).is_file()
    ):
        return ""
    lang = r["lang"]
    return select(
        base, lang, r.get("issue_fragment", ""), r["issue"], *issue_links(base, lang)
    )


def collect(parts):
    found = set()
    for part in sorted(parts):
        records = json.loads(part.read_text())
        for r in records:
            scan_checks.apply(r)
            if (
                r["id"].isdigit()
                and scan_checks.key(r) in scan_checks.disputed_issues()
            ):
                if review := scan_checks.secondary(r, alternative(r, original(r))):
                    r["scan"] = {"review": review}
        if all(
            r["state"] == "stored" and not r.get("scan", {}).get("review")
            for r in records
        ):
            continue
        for r, o in zip(records, entries(LIST / part.name), strict=True):
            if r["state"] == "stored" and not r.get("scan", {}).get("review"):
                continue
            assert r["id"] == o["id"]
            r["issue_fragment"] = urldefrag(o["url"]).fragment
            if extract_scan(r):
                continue
            url = volume(r)
            if url and url not in found:
                found.add(url)
                print("stored" if fetch(url) else "unavailable", url, flush=True)
    print("Distinct linked Gazette volumes:", len(found), flush=True)


if __name__ == "__main__":
    collect(Path(".cache/resolved").glob("[cp]*[0-9]"))
