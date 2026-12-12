"""Count each catalogue record once by year, pairing method and reader format."""

import csv
import io
import re
from collections import Counter, defaultdict
from pathlib import Path

PATH = Path("results/coverage.tsv")
FORMATS = ("parallel", "web", "pdf", "extract", "volume", "empty", "listing")
PAIRS = ("official", "counterpart", "common_pdf", "printed", "cn_only", "pt_only")
COLUMNS = ("records", *FORMATS, *PAIRS)


def pairing(key, cn, pt):
    if not cn or not pt:
        return "cn_only" if cn else "pt_only"
    if key.isdigit():
        return "official" if cn[8] and pt[8] else "counterpart"
    if key.startswith("pdf-"):
        return "common_pdf"
    assert key.startswith("print-"), key
    return "printed"


def source_format(editions):
    """Match the reader's mutually exclusive filters, including empty HTML."""
    stored = [e for e in editions if e[4] == "stored"]
    web = sum(
        not e[3].lower().endswith(".pdf") and not (len(e) > 11 and "empty" in e[11])
        for e in stored
    )
    if web:
        return "parallel" if web == 2 else "web"
    if any(e[6] or e[3].lower().endswith(".pdf") for e in stored):
        return "pdf"
    if stored:
        return "empty"
    if any("#page=" in e[10] for e in editions):
        return "extract"
    return "volume" if any(e[10] for e in editions) else "listing"


def summarize(index):
    per_year = defaultdict(Counter)
    for key, row in index.items():
        if key == "BL":
            continue
        cn, pt = row[1:3]
        editions = [e for e in (cn, pt) if e]
        years = {
            m[0]
            for e in editions
            if (m := re.search(r"(?:18|19|20)\d\d(?=/\d\d/\d\d)", e[2]))
        }
        assert len(years) <= 1, (key, years)
        year = (
            next(iter(years))
            if years
            else (row[4][2][:4] if row[4] else "") or "unknown"
        )
        assert year == "unknown" or re.fullmatch(r"[0-9]{4}", year)
        counts = per_year[year]
        counts["records"] += 1
        counts[pairing(key, cn, pt)] += 1
        counts[source_format(editions)] += 1
    return {
        year: {k: values[k] for k in COLUMNS}
        for year, values in sorted(per_year.items(), reverse=True)
    }


def check(index, release, update):
    table = summarize(index)
    out = io.StringIO()
    writer = csv.DictWriter(
        out, fieldnames=("year", *COLUMNS), delimiter="\t", lineterminator="\n"
    )
    writer.writeheader()
    totals = Counter()
    for year, values in table.items():
        assert sum(values[k] for k in FORMATS) == values["records"]
        assert sum(values[k] for k in PAIRS) == values["records"]
        totals.update(values)
        writer.writerow(dict(year=year, **values))
    stats = release["stats"]
    assert totals["records"] == stats["catalogue_records"]
    assert totals["official"] == stats.get("paired_official", 0)
    assert totals["counterpart"] == stats.get("paired_counterpart", 0)
    assert totals["common_pdf"] == stats.get("paired_pdf", 0)
    assert totals["printed"] == stats.get("paired_print", 0)
    assert sum(totals[k] for k in PAIRS[:4]) + 1 == stats["paired"]
    if update:
        release["coverage"] = table
        PATH.write_text(out.getvalue(), encoding="utf8")
    assert release["coverage"] == table
    assert PATH.read_text(encoding="utf8") == out.getvalue()
    print("Catalogue records by reader format:", {k: totals[k] for k in FORMATS})
