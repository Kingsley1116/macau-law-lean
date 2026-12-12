"""Collect linked original PDFs once per URL. Keep snapshots local."""

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urldefrag

import harvest
from harvest import fetch, safe
from parse import source
from legacy import linked_pdf
from judgments import reviewed as judgment
from targets import inspect, published


def original(r):
    if r["state"] != "stored":
        return ""
    base, frag = urldefrag(r["source"])
    if base.lower().endswith(".pdf"):
        return base
    s, anchors = source(base, r["lang"])
    if frag:
        pos = anchors.get(frag, [])
        if len(pos) != 1:
            return ""
        end = min(
            (n for locs in anchors.values() for n in locs if n > pos[0]), default=len(s)
        )
        s = s[pos[0] : end]
    # The Gazette metadata box precedes the text. Do not select attached forms.
    s = s[:100000]
    if ".pdf" not in s.lower():
        return ""
    for m in re.finditer(
        r"""href\s*=\s*["']([^"']+\.pdf)["'][^>]*>(.*?)</a>""", s, re.S | re.I
    ):
        if not re.search(
            "原始 PDF|original em formato PDF|原始PDF|original.*PDF", m[2], re.I
        ):
            continue
        url = (
            m[1]
            .replace("http://images.bo.dsaj.gov.mo/", "https://images.bo.dsaj.gov.mo/")
            .replace("images.bo.dsaj.gov.mo//", "images.bo.dsaj.gov.mo/")
        )
        if safe(url) and url.startswith("https://images.bo.dsaj.gov.mo/"):
            return url
    return ""


def alternative(r, primary):
    """Second official route to a missing PDF, never inferred from a filename."""
    if r["state"] != "stored" or (primary and harvest.file(primary).is_file()):
        return ""
    if r["source"].lower().endswith(".pdf"):
        return ""
    if court := judgment(r):
        return court[1] if court[0] == r["source"] else ""
    dest = linked_pdf(r)
    if not dest or dest == primary:
        return ""
    # Require the unique item-level link on the same dated issue as the
    # instrument, plus an independently matching heading and date in the HTML.
    link = r["source"]
    day = published(link, r["lang"])
    if not day or day.replace("-", "/") not in r["issue"]:
        return ""
    if inspect(link, r["lang"], r["title"], r["issue"])[0] != "matched":
        return ""
    if dest.rsplit("/", 1)[0] != r["url"].rsplit("/", 1)[0].replace(
        "https://bo.dsaj.gov.mo/", "https://images.bo.dsaj.gov.mo/"
    ):
        return ""
    return dest


def recover():
    """Run after the PDF worker finishes and keep its primary-link evidence."""
    seen = set()
    for p in sorted(Path(".cache/pdf").glob("[cp]*[0-9]")):
        items = json.loads(p.read_text())
        for row in json.loads((Path(".cache/resolved") / p.name).read_text()):
            primary = items.get(row["id"], ["", False])[0]
            url = alternative(row, primary)
            if url and url not in seen:
                seen.add(url)
                print("issue-pdf", p.name, row["id"], url, fetch(url), flush=True)


def process(watch):
    dest = Path(".cache/pdf")
    dest.mkdir(exist_ok=True)
    # Use a fixed revision for the lifetime of a worker. A subsequent pass
    # can then detect rules edited while a long harvest was in progress.
    rules_changed = max(
        p.stat().st_mtime_ns
        for p in (Path(__file__), Path(__file__).with_name("parse.py"))
    )
    harvest.INTERVAL = 0.40
    with ThreadPoolExecutor(3) as pool:
        while True:
            paths = sorted(
                (p for p in Path(".cache/resolved").glob("*") if p.name[2:].isdigit()),
                key=lambda p: int(p.name[2:]),
            )
            for p in paths:
                out = dest / p.name
                pending = harvest.pending_partition(p, out, rules_changed)
                if pending is None:
                    continue
                stamp, rows = pending
                urls = {r["id"]: original(r) for r in rows}
                urls = {k: v for k, v in urls.items() if v}
                files = sorted(set(urls.values()))
                ok = dict(zip(files, pool.map(fetch, files)))
                result = {k: [u, ok[u]] for k, u in urls.items()}
                harvest.save_partition(out, stamp, result)
                print(p.name, len(urls), sum(ok.values()), flush=True)
            if not watch or Path(".cache/resolve.done").exists():
                break
            time.sleep(15)


if __name__ == "__main__":
    process("--watch" in sys.argv)
    if "--watch" not in sys.argv:
        recover()
