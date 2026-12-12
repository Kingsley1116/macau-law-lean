"""Rebuild an exact published snapshot in isolation without network access."""

import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from contextlib import chdir
from itertools import zip_longest
from pathlib import Path

from readback import digest
from roundtrip import inputs

ROOT = Path(__file__).resolve().parents[1]


def replay(cache, offline=False):
    expected = json.loads((ROOT / "results/release.json").read_text())
    if expected["partial"] or not expected.get("roundtrip"):
        raise SystemExit("Replay needs a completed release with round-trip evidence.")
    for name, sha in expected["sha256"].items():
        if digest(ROOT / name) != sha:
            raise SystemExit(f"Saved artifact differs from release: {name}")
    sources = ("list", "resolved", "files", "status", "pdf", "texts")
    for name in sources:
        if not (cache / name).is_dir():
            raise SystemExit(f"Missing snapshot directory: {cache / name}")
    if not offline and not (ROOT / ".lake/build/bin/mocheck").is_file():
        raise SystemExit(
            "Run scripts/check.sh first or use --offline for Python checks."
        )
    with tempfile.TemporaryDirectory(prefix="macau-replay-") as tmp:
        work = Path(tmp)
        for d in (".cache", "data", "results", "site"):
            (work / d).mkdir()
        for name in sources:
            (work / ".cache" / name).symlink_to(cache / name, target_is_directory=True)
        for name in ["MacauLaw", *([] if offline else [".lake"])]:
            (work / name).symlink_to(ROOT / name, target_is_directory=True)
        for name in (
            "data/rules.psv",
            "data/scope-checks.tsv",
            "data/scan-checks.tsv",
            "data/issue-pages.tsv",
            "results/roundtrip.tsv",
        ):
            shutil.copyfile(ROOT / name, work / name)
        # A fresh round trip would also include unreferenced cached sources.
        with chdir(work), Path("results/roundtrip.tsv").open() as stream:
            saved = (row["path"] for row in csv.DictReader(stream, delimiter="\t"))
            for path, original in zip_longest(map(str, inputs()), saved):
                if path != original:
                    raise SystemExit(f"Round-trip inputs differ: {path} vs {original}")
        # Only ephemeral outputs are writable by the publisher. No collector runs.
        subprocess.run(
            [sys.executable, str(ROOT / "scripts/publish.py")], cwd=work, check=True
        )
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/evidence.py"),
                "--update",
                "--local",
                *(["--offline"] if offline else []),
            ],
            cwd=work,
            check=True,
        )
        actual = json.loads((work / "results/release.json").read_text())
        if actual != expected:
            changed = [
                k
                for k in actual.keys() | expected.keys()
                if actual.get(k) != expected.get(k)
            ]
            files = [
                p
                for p, sha in expected["sha256"].items()
                if sha != actual["sha256"].get(p)
            ]
            raise SystemExit("Snapshot differs: " + ", ".join(sorted(changed + files)))
        # The browser manifest contains the checksums, so it cannot hash itself.
        browser = ROOT / "site/release.js"
        if not browser.is_file() or digest(browser) != digest(work / "site/release.js"):
            raise SystemExit("Saved artifact differs from release: site/release.js")
        print(
            "Independent replay matches every saved checksum, text chunk and statistic."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", nargs="?", type=Path, default=ROOT / ".cache")
    parser.add_argument(
        "--offline", action="store_true", help="skip compiled Lean checks"
    )
    args = parser.parse_args()
    replay(args.snapshot.resolve(), args.offline)
