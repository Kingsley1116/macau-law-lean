"""Trace the whole-diploma confirmation tables. Exclude partial and repeal lists."""

import re
import subprocess
from collections import Counter, defaultdict
from datetime import date

from dates import MONTHS
from parse import fold, number, numerals

# Gazette IDs, law serials, ordinal of the relevant annex.
# Only the first and adjacent annex headings delimit the table. Reprinted
# statutes later in the same document may have their own annexes.
LAWS = {
    "38946": ("11/2017", 1),
    "41368": ("20/2019", 1),
    "45419": ("26/2024", 3),
    "45420": ("27/2024", 4),
}
FIELDS = "law annex ordinal cn_block cn_ref cn_date pt_block pt_ref pt_date target catalogue_cn catalogue_pt publication comparison label_check"
SERIAL = r"([0-9]+/[0-9]{2}(?:/M)?)"
CN = re.compile(rf"第{SERIAL}號(法律|法令)")
PT = re.compile(rf"(Lei|Decreto-Lei) n.º {SERIAL}")
CN_ROW = re.compile(rf"({numerals})月({numerals})日(.+)")
PT_ROW = re.compile(r"(.+), (?:de )?([0-9]{1,2})(?:\.?º)? de (\S+)")
LABEL = re.compile(r"不生效 經第([0-9]+/[0-9]{4}|xxx)號法律確定不生效")


def code(title, lang):
    """Do not discard the /M suffix or conflate a lei with a decreto-lei."""
    if lang == "cn" and (m := CN.fullmatch(title)):
        return ("lei-" if m[2] == "法律" else "dl-") + m[1]
    if lang == "pt" and (m := PT.fullmatch(title)):
        return ("lei-" if m[1] == "Lei" else "dl-") + m[2]
    return ""


def printed(text, lang):
    """The four annexes concern diplomas from 1976 through 1999."""
    if lang == "cn" and (m := CN_ROW.fullmatch(text)):
        key = code(m[3], lang)
        day, month = number(m[2]), number(m[1])
    elif lang == "pt" and (m := PT_ROW.fullmatch(text)):
        key = code(m[1], lang)
        day, month = int(m[2]), MONTHS.index(fold(m[3])) + 1
    else:
        raise ValueError(("unexpected annex cell", lang, text))
    if not key:
        raise ValueError(("invalid annex reference", lang, text))
    year = 1900 + int(key.split("/")[1])
    if not 1976 <= year <= 1999:
        raise ValueError(("invalid year", year))
    return key, date(year, month, day).isoformat()


def table(blocks, lang, annex):
    def title(n):
        return (
            "附件" + "〇一二三四五"[n]
            if lang == "cn"
            else "ANEXO " + ["", "I", "II", "III", "IV", "V"][n]
        )

    first = blocks.index(title(annex))
    end = blocks.index(title(annex + 1), first + 1)
    out = []
    for i in range(first + 1, end):
        if m := re.fullmatch(r"([0-9]+)\.", blocks[i - 1]):
            if int(m[1]) != len(out) + 1:
                raise ValueError(("unexpected ordinal", i, m[1]))
            out.append((str(i + 1), *printed(blocks[i], lang)))
    if not out or out[-1][0] != str(end):
        raise ValueError(("incomplete confirmation annex", lang, annex))
    return out


def catalogue(index):
    reverse = defaultdict(set)
    records = {}
    for k, rec in index.items():
        if not rec[1] or not rec[2]:
            continue
        cn, pt = code(rec[1][0], "cn"), code(rec[2][0], "pt")
        if not cn or not pt:
            continue
        days = [re.findall(r"[0-9]{4}/[0-9]{2}/[0-9]{2}", r[2]) for r in rec[1:3]]
        if days[0] != days[1] or len(days[0]) != 1:
            continue
        stamp = date.fromisoformat(days[0][0].replace("/", "-")).isoformat()
        records[k] = (cn, pt, stamp)
        for serial in (cn, pt):
            reverse[serial].add(k)
    return reverse, records


def compare(left, right, record):
    if left[1] != right[1]:
        return "serial"
    if left[2] != right[2]:
        return "date"
    if not record:
        return "missing"
    if (left[1], right[1]) != record[:2]:
        return "catalogue-serial"
    return "aligned" if left[2] == record[2] else "catalogue-date"


def label_check(status, law):
    if not status:
        return "unknown"
    match = LABEL.fullmatch(status[3])
    if not match:
        return "other"
    if match[1] == "xxx":
        return "placeholder"
    return "same" if match[1] == law else "different"


def joined(index, tables):
    reverse, records = catalogue(index)
    for law, (law_number, annex) in LAWS.items():
        if law not in index:
            continue
        cn, pt = tables[law, "cn"], tables[law, "pt"]
        for i, (a, b) in enumerate(zip(cn, pt, strict=True), 1):
            # Either language may identify the record. Never silently trim
            # a suffix or choose between two distinct catalogue IDs.
            targets = reverse[a[1]] | reverse[b[1]]
            k = next(iter(targets)) if len(targets) == 1 and a[1] == b[1] else "-"
            rec = records.get(k)
            label = label_check(index[k][4], law_number) if rec else "unknown"
            yield [
                law,
                str(annex),
                str(i),
                *a,
                *b,
                k,
                *(rec or ("-", "-", "-")),
                compare(a, b, rec),
                label,
            ]


def summary(entries):
    counts = Counter()
    for row in entries:
        counts["confirmation_rows"] += 1
        counts["confirmation_" + row[-2].replace("-", "_")] += 1
        counts["confirmation_label_" + row[-1]] += 1
    return counts


def audit(index, entries, stats, use_lean, local_tables=None):
    tables = defaultdict(list)
    for row in entries:
        key, annex, num = row[:3]
        assert key in LAWS and annex == str(LAWS[key][1])
        for lang, offset in (("cn", 3), ("pt", 6)):
            seq = tables[key, lang]
            block, ref, stamp = row[offset : offset + 3]
            assert int(num) == len(seq) + 1
            assert int(block) > (int(seq[-1][0]) if seq else 0)
            assert re.fullmatch(r"(?:dl|lei)-" + SERIAL, ref)
            day = date.fromisoformat(stamp)
            assert day.isoformat() == stamp and day.year == 1900 + int(
                ref.split("/")[1]
            )
            seq.append((block, ref, stamp))
    assert set(tables) == {
        (law, l) for law in LAWS if law in index for l in ("cn", "pt")
    }
    if local_tables is not None:
        assert local_tables == tables
    assert list(joined(index, tables)) == entries
    assert summary(entries) == {
        k: v for k, v in stats.items() if k.startswith("confirmation_")
    }
    if use_lean:
        lines = []
        for row in entries:
            fields = row[:13]
            for i in (5, 8, 12):
                if fields[i] != "-":
                    fields[i] = fields[i].replace("-", "")
            lines.append("\t".join(fields) + "\n")
        lean = subprocess.run(
            [".lake/build/bin/mocheck", "--confirmations"],
            input="".join(lines),
            text=True,
            capture_output=True,
            check=True,
        )
        assert lean.stdout.splitlines() == [
            "\t".join([r[0], r[2], r[9], r[13]]) for r in entries
        ]
    print(
        "Checked confirmation references, differing dates, differing catalogue codes:",
        len(entries),
        stats.get("confirmation_date", 0),
        stats.get("confirmation_catalogue_serial", 0),
    )
