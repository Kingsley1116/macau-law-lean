"""Lookup by catalogue ID (BL for Basic Law), official number or title."""

import argparse
import csv
import gzip
import unicodedata
from pathlib import Path


def fold(s):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", s.lower())
        if not unicodedata.combining(c) and not c.isspace()
    )


def lookup(q):
    with gzip.open("data/editions.tsv.gz", "rt", encoding="utf8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if q.isdigit() or q == "BL":
                if row["id"] == q:
                    yield row
            elif fold(q) in fold(row["summary"]):
                yield row


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--article")
    a = ap.parse_args()
    from itertools import islice

    rows = list(islice(lookup(a.query), a.limit))
    if not rows:
        raise SystemExit("No matches")
    for row in rows:
        print(row["id"], row["lang"], row["title"], row["state"], row["extraction"])
        print(row["summary"])
        print(row["source"] or row["issue_url"], row["sha256"])
        if a.article:
            with gzip.open("results/trees.tsv.gz", "rt") as f:
                for line in f:
                    if line.startswith(row["id"] + "\t" + row["lang"] + "\t"):
                        hits = [
                            v.split(":")[-1]
                            for v in line.strip().split("\t")[5:]
                            if v.startswith(f"A:{a.article}:")
                        ]
                        print("Text blocks:", ", ".join(hits) or "not indexed")
                        break
        loc = "basic/" + (a.article or "1") if row["id"] == "BL" else "law/" + row["id"]
        print(Path("site/index.html").resolve().as_uri() + "#" + loc)
