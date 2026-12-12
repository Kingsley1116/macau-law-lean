"""Keep a disputed historical PDF as evidence, separate from an edition."""

import csv
import hashlib
import re
from functools import lru_cache
from pathlib import Path

from harvest import file, safe

ACCEPTED = {"match", "supplement"}
CONFLICTS = {"mismatch", "uncertain", "partial", "serial"}
INPUT = Path("data/scan-checks.tsv")
FIELDS = (
    "lang issue_url issue title url sha256 decision page printed_page heading".split()
)


def key(r):
    return r["lang"], r.get("issue_url", r.get("url")), r["issue"], r["title"]


@lru_cache(1)
def checks():
    output = {}
    with INPUT.open(encoding="utf8", newline="") as stream:
        table = csv.DictReader(stream, delimiter="\t")
        assert table.fieldnames == FIELDS
        for row in table:
            ident = key(row), row["url"]
            assert ident not in output and row["lang"] in ("cn", "pt")
            assert row["decision"] in ACCEPTED | CONFLICTS
            assert row["heading"] and row["printed_page"] and int(row["page"]) >= 1
            assert safe(row["issue_url"]) and safe(row["url"])
            assert row["url"].lower().endswith(".pdf")
            assert re.fullmatch("[a-f0-9]{64}", row["sha256"])
            output[ident] = row
    return output


def location(row, digest):
    if row["sha256"] != digest:
        return {"scan": "changed"}
    return {
        "scan": row["decision"],
        "page": int(row["page"]),
        "printed": row["printed_page"],
        "heading": row["heading"],
    }


@lru_cache(1)
def disputed_issues():
    return {item for (item, _), row in checks().items() if row["decision"] in CONFLICTS}


def secondary(r, url):
    """Separate a disputed PDF from a valid web edition without losing either."""
    if not url or not r["id"].isdigit():
        return None
    check = checks().get((key(r), url))
    if not check or check["decision"] not in CONFLICTS:
        return None
    path = file(url)
    digest = "-"
    if path.is_file():
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"url": url, "sha256": digest, **location(check, digest)}


def apply(r):
    """Re-evaluate only reviewed index links. Preserve the collection unchanged."""
    url = r["source"]
    if r["state"] != "stored" or r["id"].isdigit() or not url.lower().endswith(".pdf"):
        return False
    row = checks().get((key(r), url))
    if not row:
        return False
    with file(url).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    loc = location(row, digest)
    r["scan"] = loc
    if loc["scan"] in ACCEPTED:
        return False
    r.update(
        state="unlinked",
        source="",
        via="scan-review",
        issue_problem="scan-" + loc["scan"],
        observed=loc.get("heading", ""),
        listed_source=url,
    )
    return True


# A verified heading in a whole issue is separate from the decision on the
# item link. A local print ID identifies an issue, supplement, date and title
# number, independent of the position of the listing in a future harvest.
STARTS = Path("data/issue-pages.tsv")
START_FIELDS = "id url sha256 page printed_page heading".split()


@lru_cache(1)
def starts():
    output = {}
    with STARTS.open(encoding="utf8", newline="") as stream:
        table = csv.DictReader(stream, delimiter="\t")
        assert table.fieldnames == START_FIELDS
        for r in table:
            assert re.fullmatch(r"print-[a-f0-9]{16}|[0-9]+:(?:cn|pt)", r["id"])
            assert safe(r["url"]) and r["url"].lower().endswith(".pdf")
            assert re.fullmatch("[a-f0-9]{64}", r["sha256"])
            assert r["heading"] and r["printed_page"] and int(r["page"]) >= 1
            ident = r["id"], r["url"], r["sha256"]
            assert ident not in output
            output[ident] = dict(
                page=int(r["page"]), printed=r["printed_page"], heading=r["heading"]
            )
    return output


def start(doc, url, digest, lang=""):
    # Some issues print the two languages on different pages.
    address = f"{doc}:{lang}" if doc.isdigit() else doc
    return starts().get((address, url, digest))


def same_heading(first, second):
    """Additional evidence required if the two indexes link different PDFs."""
    return bool(
        first
        and second
        and first.get("scan") == second.get("scan") == "match"
        and first.get("heading")
        and first["heading"] == second.get("heading")
        and first.get("printed") not in (None, "", "-")
        and first["printed"] == second.get("printed")
    )
