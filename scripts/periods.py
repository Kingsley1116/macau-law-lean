"""Compare a query day only with explicit date ranges in original LegisMac labels."""

import re
import subprocess
from collections import Counter
from datetime import date, timedelta

DAY = "2026-12-12"
FIELDS = "id group start end query position"
SPAN = re.compile(
    r"(?:生效|部份生效|部分生效) （生效期間：([0-9]{4}-[0-9]{2}-[0-9]{2}) - ([0-9]{4}-[0-9]{2}-[0-9]{2})）"
)


def period(label):
    if not (m := SPAN.fullmatch(label)):
        return None
    start, end = map(date.fromisoformat, m.groups())
    if end < start:
        raise ValueError(f"Reversed dates in LegisMac label: {label}")
    return start, end


def position(start, end, day):
    return "before" if day < start else "after" if day > end else "inside"


def extract(records):
    day = date.fromisoformat(DAY)
    for key, group, label in records:
        if bounds := period(label):
            start, end = bounds
            yield [
                key,
                group,
                start.isoformat(),
                end.isoformat(),
                DAY,
                position(start, end, day),
            ]


def summary(items):
    stats = Counter("period_" + row[-1] for row in items)
    stats["period_rows"] = len(items)
    stats["period_partial"] = sum(row[1] == "partial" for row in items)
    return stats


def check(items, index, stats, use_lean):
    assert (
        list(extract((k, r[5], r[4][3]) for k, r in sorted(index.items()) if r[4]))
        == items
    )
    assert summary(items) == {k: v for k, v in stats.items() if k.startswith("period_")}
    if not use_lean:
        return
    lines = []
    answers = []
    for key, _, a, b, query, _ in items:
        start, end, day = map(date.fromisoformat, [a, b, query])
        for d in (day, start - timedelta(days=1), start, end, end + timedelta(days=1)):
            lines.append(
                f"{key}\t{start.toordinal()}\t{end.toordinal()}\t{d.toordinal()}\n"
            )
            answers.append(f"{key}\t{d.toordinal()}\t{position(start, end, d)}")
    result = subprocess.run(
        [".lake/build/bin/mocheck", "--periods"],
        input="".join(lines),
        text=True,
        capture_output=True,
        check=True,
    )
    assert result.stdout.splitlines() == answers
    print(
        "Checked explicit LegisMac periods, date comparisons:", len(items), len(answers)
    )
