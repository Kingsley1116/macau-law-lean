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


def process(watch):
    dest = Path(".cache/pdf")
    dest.mkdir(exist_ok=True)
    harvest.INTERVAL = 0.40
    with ThreadPoolExecutor(3) as pool:
        while True:
            paths = sorted(
                (p for p in Path(".cache/resolved").glob("*") if p.name[2:].isdigit()),
                key=lambda p: int(p.name[2:]),
            )
            for p in paths:
                out = dest / p.name
                if out.exists():
                    continue
                rows = json.loads(p.read_text())
                urls = {r["id"]: original(r) for r in rows}
                urls = {k: v for k, v in urls.items() if v}
                files = sorted(set(urls.values()))
                ok = dict(zip(files, pool.map(fetch, files)))
                result = {k: [u, ok[u]] for k, u in urls.items()}
                tmp = out.with_suffix(".tmp")
                tmp.write_text(json.dumps(result))
                tmp.replace(out)
                print(p.name, len(urls), sum(ok.values()), flush=True)
            if not watch or Path(".cache/resolve.done").exists():
                break
            time.sleep(15)


if __name__ == "__main__":
    process("--watch" in sys.argv)
