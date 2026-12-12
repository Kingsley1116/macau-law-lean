"""Preserve initial lookups and attach separately reviewed places to check."""

import csv
import io
import re
from pathlib import Path

from addresses import includes
from parse import number, numerals
from readback import text_chunk

INPUT = Path("data/scope-checks.tsv")
OUTPUT = Path("results/lookup-review.tsv")
FIELDS = [
    "id",
    "lang",
    "block",
    "target",
    "resolution",
    "blocks",
    "relation",
    "context",
    "candidate",
    "candidate_lang",
    "position",
    "page",
    "printed_page",
]


def reviewed():
    checks = {}
    with INPUT.open(encoding="utf8", newline="") as stream:
        for r in csv.DictReader(stream, delimiter="\t"):
            key = tuple(r[k] for k in FIELDS[:4])
            assert key not in checks
            assert r["relation"] in (
                "amendment",
                "adoption",
                "annex",
                "volume",
                "parallel",
                "point",
                "repeal",
            )
            assert r["clue"] and r["candidate_lang"] in ("cn", "pt")
            assert all(
                re.fullmatch("[0-9a-f]{64}", r[k])
                for k in ("source_sha256", "candidate_sha256")
            )
            checks[key] = r
    return checks


def candidate(r, sha, volumes, nodes):
    """Invalidate a review when the source or candidate changes."""
    src = (r["id"], r["lang"])
    dst = (r["candidate"], r["candidate_lang"])
    kind = r["relation"]
    if sha.get(src) != r["source_sha256"]:
        return False
    if kind == "volume":
        return (
            volumes.get(dst) == r["candidate_sha256"]
            and r["position"] == "-"
            and int(r["page"]) > 0
            and int(r["printed_page"]) > 0
        )
    if sha.get(dst) != r["candidate_sha256"]:
        return False
    if kind == "point":
        return src == dst and int(r["position"]) > 0
    sections = nodes.get(dst, [])
    start = next((p for k, _, p in sections if k == "X"), None)
    # A single explicit range note is kept distinct from an article body.
    tag = "R" if kind == "repeal" else "A"
    matches = [
        p
        for k, n, p in sections
        if k == tag
        and includes(n, r["target"])
        and ((start is not None and p > start) == (kind == "annex"))
    ]
    return matches == [int(r["position"])]


def review(rows, release, index, update, local):
    checks = reviewed()
    sources = {(r["id"], r["lang"]) for r in checks.values()}
    dests = {(r["candidate"], r["candidate_lang"]) for r in checks.values()}
    involved = sources | dests
    hashes = {}
    nodes = {}
    for k, l, _, _, sha, *fields in rows("results/trees.tsv.gz", False):
        if (k, l) in involved:
            hashes[k, l] = sha
        if (k, l) in dests:
            nodes[k, l] = [
                (t, n, int(p))
                for x in fields
                if x[0] in "ARX"
                for t, n, _, p in [x.split(":")]
            ]
    volumes = {
        (r["id"], r["lang"]): r["sha256"]
        for r in rows("results/volumes.tsv.gz")
        if r["scope"] == "issue"
    }
    report = []
    for row in rows("results/addresses.tsv.gz"):
        if row["resolution"] not in ("outside", "ambiguous"):
            continue
        key = tuple(row[k] for k in FIELDS[:4])
        if row["resolution"] == "ambiguous":
            row["relation"] = "multiple"
        elif (r := checks.get(key)) and candidate(r, hashes, volumes, nodes):
            if local:
                host = text_chunk(index[key[0]][3], release)[key[0]][key[1]][0]
                assert r["clue"] in host[int(r["context"]) - 1]
                if r["relation"] == "point":
                    m = re.match(rf"^({numerals})、\s*——", host[int(r["position"]) - 1])
                    assert m and str(number(m[1])) == row["target"]
            row.update(r)
        else:
            row["relation"] = "unreviewed"
        report.append([row.get(field, "-") for field in FIELDS])
    assert len(report) == release["stats"].get("address_outside", 0) + release[
        "stats"
    ].get("address_ambiguous", 0)
    assert sum(r[6] == "multiple" for r in report) == release["indicators"].get(
        "ambiguous", 0
    )
    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", lineterminator="\n")
    writer.writerow(FIELDS)
    writer.writerows(report)
    if update:
        release["lookup_reviews"] = report
        OUTPUT.write_text(out.getvalue(), encoding="utf8")
    assert report == release["lookup_reviews"]
    assert OUTPUT.read_text(encoding="utf8") == out.getvalue()
    print(
        "Reviewed locations, multiple matches, pending:",
        sum(r[6] not in ("multiple", "unreviewed") for r in report),
        sum(r[6] == "multiple" for r in report),
        sum(r[6] == "unreviewed" for r in report),
    )
