"""Look up a document or generate a Lean witness for its paired addresses."""

import argparse
import csv
import gzip
import json
import re
import unicodedata
from itertools import islice
from pathlib import Path

from readback import assets, selected_text
from addresses import includes


def fold(s):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", s.lower())
        if not unicodedata.combining(c) and not c.isspace()
    )


def lookup(q):
    # Old catalogue rows have no official numeric ID. Accept the original
    # language/page/line even after a local association or a page overlap.
    if address := re.fullmatch(r"(cn|pt)(\d+)-(\d+)", q):
        with gzip.open("results/listing.tsv.gz", "rt", encoding="utf8") as f:
            hit = next(
                (
                    r
                    for r in csv.DictReader(f, delimiter="\t")
                    if (r["lang"], r["page"], r["row"]) == address.groups()
                ),
                None,
            )
        if not hit:
            return
        q = hit["id"]
    key = fold(q)
    with gzip.open("data/editions.tsv.gz", "rt", encoding="utf8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if (
                q.isdigit()
                or q.upper() == "BL"
                or q.startswith(("cn", "pt", "pdf-", "print-"))
                and "-" in q
            ):
                if (
                    row["id"] == q
                    or row["id"] == q.upper()
                    or row.get("listing_id") == q
                ):
                    yield row
            elif key in fold(row["summary"]):
                yield row


def addresses(ids, article):
    out = {}
    with gzip.open("results/trees.tsv.gz", "rt") as f:
        for line in f:
            if line.split("\t", 1)[0] not in ids:
                continue
            key, lang, _, _, _, *nodes = line.rstrip("\n").split("\t")
            out[key, lang] = [
                int(n.split(":")[-1])
                for n in nodes
                if n[0] in "AR" and includes(n.split(":")[1], article)
            ]
    return out


def witness(rows, positions):
    if len(rows) != 2 or len({r["id"] for r in rows}) != 1:
        raise SystemExit("Use a single paired ID")
    print("import MacauLaw.Catalogue\nimport MacauLaw.References\nopen MacauLaw")
    for r in rows:
        k, l = r["id"], r["lang"]
        value = "true" if r["state"] == "stored" else "false"
        sha = "" if r["sha256"] == "-" else r["sha256"]
        print(
            f'def {l} : Edition := ⟨{json.dumps(k)}, .{l}, {value}, {int(r["bytes"])}, "{sha}"⟩'
        )
        print(f"example : {l}.valid = true := by decide")
        if positions:
            hits = positions[k, l]
            outcome = (
                "outside"
                if not hits
                else "uncertain"
                if len(hits) == 1
                else "ambiguous"
            )
            print(f"def {l}Blocks : List Nat := {hits}")
            print(
                f"example : resolve false ({l}Blocks.map (fun _ => .unknown)) = .{outcome} := by decide"
            )
    print("example : cn.pairs pt = true := by decide")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--article")
    ap.add_argument("--lang", choices=("cn", "pt"))
    ap.add_argument(
        "--text",
        action="store_true",
        help="show numbered text blocks, including repeated article numbers",
    )
    ap.add_argument(
        "--files",
        action="store_true",
        help="locate the raw HTML/PDF and corresponding local Lean modules",
    )
    ap.add_argument(
        "--verify",
        action="store_true",
        help="also check the selected source and module checksums",
    )
    ap.add_argument(
        "--lean",
        action="store_true",
        help="emit a self-contained snapshot example for lake env lean",
    )
    a = ap.parse_args()
    if a.limit < 1:
        ap.error("--limit must be positive")
    if a.lean and (a.lang or a.text or a.files or a.verify):
        ap.error("--lean requires both languages and emits only Lean source")
    rows = list(
        islice(
            (r for r in lookup(a.query) if not a.lang or r["lang"] == a.lang), a.limit
        )
    )
    if not rows:
        raise SystemExit("No matches")
    positions = addresses({r["id"] for r in rows}, a.article) if a.article else {}
    if a.lean:
        witness(rows, positions)
        return
    try:
        texts = selected_text(rows, a.article) if a.text else {}
        local = assets(rows, a.verify) if a.files or a.verify else {}
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    for r in rows:
        key, lang = r["id"], r["lang"]
        print(key, lang, r["title"], r["state"], r["extraction"])
        print(r["summary"])
        print(r["source"] or r["issue_url"], r["sha256"])
        hits = positions.get((key, lang), [])
        if a.article:
            print("Text blocks:", ", ".join(map(str, hits)) or "not indexed")
        if key == "BL":
            loc = "basic/" + (a.article or "1")
        else:
            loc = "law/" + key
            if len(hits) == 1:
                loc += f"?lang={lang}&pos={hits[0]}"
        print(Path("site/index.html").resolve().as_uri() + "#" + loc)
        for url, raw, module in local.get((key, lang), []):
            kind = (
                "Reviewed extract (printed page 501, not the full instrument)"
                if r["state"] != "stored" and "#page=" in url
                else "Whole issue or supplement (no item-level match)"
                if r["state"] != "stored"
                else "Stored source"
                if url == r["source"]
                else "PDF"
            )
            print(kind, url)
            print(raw)
            if module:
                print(module)
            if a.verify:
                print("SHA-256 OK")
        if a.text:
            for pos, block in texts[key, lang]:
                print(f"[{pos}] {block}")
            if not texts[key, lang]:
                print("No indexed text for this selection.")


if __name__ == "__main__":
    main()
