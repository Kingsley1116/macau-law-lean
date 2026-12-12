"""For unmatched titles only, follow the listing's official document selector.

Run AFTER catalogue.py so there is one client for www.bo.dsaj.gov.mo.
Keep the official fragment, including where several instruments share one URL.
"""

import json
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
import harvest
from catalogue import ROOT
from harvest import LIST, clean, fetch, safe
from legacy import linked_pdf, short_title
from targets import check_row, inspect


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


def pdf_only(r):
    url = linked_pdf(r)
    if url and fetch(url):
        r.update(source=url, state="stored", via="issue-pdf")
        return True
    return False


def repair(watch=False):
    harvest.INTERVAL = 0.45
    todo = Path(".cache/resolved")
    session = requests.Session()
    done = set()
    last = time.monotonic()
    while True:
        for p in sorted(todo.glob("*")):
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
                for attempt in range(3):
                    time.sleep(max(0, last + 10.2 - time.monotonic()))
                    last = time.monotonic()
                    try:
                        url = redirect(session, r["lang"], r["id"])
                        print(p.name, r["id"], url, flush=True)
                        if url and fetch(url):
                            reason, dest, _ = inspect(url, r["lang"], r["title"])
                            if dest and (
                                "issue_problem" not in r
                                or reason in ("matched", "heading")
                            ):
                                r.update(source=dest, state="stored", via="redirect")
                                changed = True
                        break
                    except requests.RequestException as e:
                        print(e, flush=True)
                        time.sleep(10 * 2**attempt)
                if r["state"] != "stored":
                    changed |= pdf_only(r)
            if changed:
                tmp = p.with_suffix(".repair")
                tmp.write_text(json.dumps(rows, ensure_ascii=False))
                tmp.replace(p)
                (Path(".cache/status") / p.name).unlink(missing_ok=True)
                (Path(".cache/pdf") / p.name).unlink(missing_ok=True)
            done.add(p)
        if (
            not watch
            or (LIST / "complete").exists()
            and len(done) == len(list(LIST.glob("[cp]*[0-9]")))
        ):
            return
        time.sleep(20)


if __name__ == "__main__":
    repair("--watch" in sys.argv)
