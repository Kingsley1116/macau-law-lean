"""Recompute release counts from evidence without network access."""

import base64
import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from rules import lean, rules

ROOT = Path(".")
RESULTS = Path("results")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def rows(name, headers=True):
    with gzip.open(name, "rt", encoding="utf8", newline="") as f:
        yield from (csv.DictReader if headers else csv.reader)(f, delimiter="\t")


def check(use_lean=True, update=False):
    release = json.loads((RESULTS / "release.json").read_text())
    stats = release["stats"]
    assert not release["partial"] or "--partial" in sys.argv, "partial snapshot"
    assert Path("MacauLaw/RuleBook.lean").read_text() == lean()
    assert stats["rules"] == len(rules()) and stats["basic_articles"] == 145
    raw = Path("site/basic.js").read_text()
    basic = json.loads(raw.split("window.BASIC=")[1].split(";\nwindow.RULES=")[0])
    assert (
        json.loads(raw.split("window.RULES=")[1].split(";\nwindow.INTERNAL=")[0])
        == rules()
    )
    assert [k for k, *_ in basic if re.fullmatch(r"a\d+", k)] == [
        f"a{i}" for i in range(1, 146)
    ]
    assert all(c and p for _, _, _, _, _, c, p, *_ in basic)
    catalogue = Path("site/catalogue.js").read_text().split('"', 2)[1]
    cat = json.loads(gzip.decompress(base64.b64decode(catalogue)))
    assert len(cat) == stats["catalogue_records"] + 1
    index = {x[0]: x for x in cat}
    assert len(index) == len(cat)
    expected = {}
    counts = Counter()
    docs = {}
    for r in rows("data/editions.tsv.gz"):
        key, lang = r["id"], r["lang"]
        if key != "BL":
            counts[lang] += 1
        assert index[key][1 if lang == "cn" else 2][:6] == [
            r[f] for f in ("title", "summary", "issue", "source", "state", "issue_url")
        ]
        assert (key, lang) not in expected
        expected[key, lang] = [r["state"], r["bytes"], r["sha256"]]
        if r["state"] == "stored":
            assert re.fullmatch("[0-9a-f]{64}", r["sha256"])
            docs[r["sha256"]] = int(r["bytes"])
    assert counts == release["lists"]
    assert (
        len(docs) == stats["unique_documents"]
        and sum(docs.values()) == stats["unique_bytes"]
    )
    status = Counter()
    status_sha = set()
    for r in rows(RESULTS / "status.tsv.gz"):
        key = r["id"]
        assert key in index
        status["status_" + r["group"]] += 1
        if r["source"]:
            status_sha.add(r["sha256"])
            assert index[key][4] == [
                r[x] for x in ("source", "title", "publication", "label")
            ]
        else:
            assert not index[key][4]
    assert status.total() == stats["catalogue_records"]
    assert all(stats[x] == n for x, n in status.items())
    dates = {}
    for rec in rows(RESULTS / "dates.tsv.gz"):
        if rec["scope"] != "host":
            continue
        dates.setdefault((rec["id"], rec["lang"]), []).append(rec["date"])
    confirmed = 0
    for key, record in index.items():
        left, right = dates.get((key, "cn"), []), dates.get((key, "pt"), [])
        if len(left) == 1 and left == right:
            assert record[6] == left[0]
            confirmed += 1
        else:
            assert not record[6]
    assert confirmed == stats.get("paired_dates", 0)
    source = RESULTS / "trees.tsv.gz"
    tree_counts = [0, 0, 0]
    for key, lang, state, n, sha, *nodes in rows(source, False):
        assert expected.pop((key, lang)) == [state, n, sha]
        tree_counts[0] += 1
        tree_counts[1] += int(state == "stored")
        tree_counts[2] += len(nodes)
    assert not expected and tree_counts == [
        sum(counts.values()) + 2,
        stats["stored"],
        stats["nodes"],
    ]
    if use_lean:
        with gzip.open(source, "rb") as f:
            p = subprocess.Popen(
                [".lake/build/bin/mocheck"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            while chunk := f.read(1024 * 1024):
                p.stdin.write(chunk)
            p.stdin.close()
            actual = list(map(int, p.stdout.read().split()))
            assert p.wait() == 0 and actual == tree_counts
    indicators = Counter(r["kind"] for r in rows(RESULTS / "review.tsv.gz"))
    indicators.update("paired_" + r["kind"] for r in rows(RESULTS / "paired.tsv.gz"))
    assert indicators == release["indicators"]
    assert (
        sum(1 for _ in rows(RESULTS / "citations.tsv.gz"))
        == stats["mentions"] + stats["explicit"]
    )
    artifacts = [
        "data/editions.tsv.gz",
        "data/rules.psv",
        "site/basic.js",
        "site/catalogue.js",
        *map(str, sorted(RESULTS.glob("*.tsv.gz"))),
    ]
    if not release["partial"] and (RESULTS / "roundtrip.tsv").exists():
        hashed = {}
        names = set()
        with open(RESULTS / "roundtrip.tsv") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                assert r["path"] not in names
                names.add(r["path"])
                assert re.fullmatch("[a-f0-9]{64}", r["module_sha256"])
                hashed[r["sha256"]] = int(r["bytes"])
        assert docs.items() <= hashed.items()
        assert status_sha <= hashed.keys()
        for r in rows(RESULTS / "indexes.tsv.gz"):
            assert r["path"] in names and hashed[r["sha256"]] == int(r["bytes"])
        for pdf in rows(RESULTS / "pdf.tsv.gz"):
            if pdf["sha256"] != "-":
                assert hashed[pdf["sha256"]] == int(pdf["bytes"])
        facts = dict(files=len(names), unique=len(hashed), bytes=sum(hashed.values()))
        if update:
            release["roundtrip"] = facts
        else:
            assert release["roundtrip"] == facts
        artifacts.append("results/roundtrip.tsv")
    sums = {name: digest(Path(name)) for name in artifacts}
    if update:
        release["sha256"] = sums
        (RESULTS / "release.json").write_text(
            json.dumps(release, indent=2, sort_keys=True) + "\n"
        )
        Path("site/release.js").write_text(
            "window.RELEASE=" + json.dumps(release, sort_keys=True) + ";\n"
        )
    assert release["sha256"] == sums
    assert (
        json.loads(
            Path("site/release.js")
            .read_text()
            .removeprefix("window.RELEASE=")
            .strip()
            .removesuffix(";")
        )
        == release
    )
    print("Checked editions, stored sources, structure nodes:", *tree_counts)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    check("--offline" not in sys.argv, "--update" in sys.argv)
