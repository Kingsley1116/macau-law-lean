"""Read paired annual instalments with one explicit total. Currency unit is 0.01 MOP."""

import re

PRICE = {
    "cn": re.compile(r"\$\s*(\d{1,3}(?:,\d{3})+|\d+)\.(\d\d)(?!\d)"),
    "pt": re.compile(r"\$\s*(\d{1,3}(?:[ .]\d{3})+|\d+),(\d\d)(?!\d)"),
}
YEAR = {
    "cn": re.compile(r"((?:19|20)\d{2})\s*年"),
    "pt": re.compile(r"Ano\s+(\d{4})", re.I),
}
TOTAL = {
    "cn": re.compile(
        r"(?:金額為|整體費用仍為(?:原來的)?|費用仍為原來的)\s*(?:MOP)?\s*$"
    ),
    "pt": re.compile(r"montante(?: global(?: inicial)?)? de\s*(?:MOP)?\s*$", re.I),
}


def cents(match):
    return 100 * int(re.sub(r"\D", "", match[1])) + int(match[2])


def extract(blocks, lang):
    """Each amount after the stated total must occupy an entire cell after its year."""
    entries = [(pos, t) for pos, t in enumerate(blocks, 1) if "$" in t]
    if len(entries) < 3:
        return []
    pos, head = entries[0]
    marker = "分段支付" if lang == "cn" else "escalonamento"
    if head.count("$") != 1 or marker not in head.lower():
        return []
    match = PRICE[lang].search(head)
    if not match or not TOTAL[lang].search(head[: match.start()]):
        return []
    units = r"澳門(?:幣|元)" if lang == "cn" else r"\bpatacas\b"
    if not re.search(r"\bMOP\s*\$", head, re.I) and not re.search(
        units, head[match.end() :], re.I
    ):
        return []
    result = [(0, pos, cents(match))]
    previous = pos
    for pos, txt in entries[1:]:
        m = PRICE[lang].fullmatch(txt.removeprefix("MOP").strip())
        year = YEAR[lang].fullmatch(blocks[pos - 2])
        # Amendments may state the unchanged total in the preamble, followed
        # by a power clause and a numbered instruction to reschedule it.
        amended = (
            len(result) == 1
            and pos - previous == 4
            and blocks[pos - 4].startswith(
                "行政長官行使" if lang == "cn" else "Usando da faculdade"
            )
            and blocks[pos - 3].startswith("一、" if lang == "cn" else "1.")
            and marker in blocks[pos - 3].lower()
        )
        if not m or not year or (pos - previous not in (2, 3) and not amended):
            return []
        if pos - previous == 3 and (
            re.search(r"\d[ \d.,]*\d", blocks[pos - 3])
            or YEAR[lang].fullmatch(blocks[pos - 3])
        ):
            return []
        result.append((int(year[1]), pos, cents(m)))
        previous = pos
    if len(result) - 1 != sum(bool(YEAR[lang].fullmatch(line)) for line in blocks):
        return []
    return result


def paired(title, cn, pt):
    if not re.fullmatch(r"第\d+/\d+號行政長官批示", title) or not cn or not pt:
        return []
    left, right = extract(cn, "cn"), extract(pt, "pt")
    if not left or [a for a, *_ in left] != [b for b, *_ in right]:
        return []
    records = [
        [year, i, a, j, b] for (year, i, a), (_, j, b) in zip(left, right, strict=True)
    ]
    if any(sum(r[i] for r in records) >= 2**53 for i in (2, 4)):
        return []
    return records


def summary(records):
    """Count comparisons by printed row, including years repeated for separate suppliers."""
    total, *steps = records
    cn = sum(row[2] for row in steps)
    pt = sum(row[4] for row in steps)
    mismatches = sum(row[2] != row[4] for row in steps)
    return [len(steps), total[2], total[4], cn, pt, mismatches]


def observation(values):
    def money(value):
        return f"{value // 100:,}.{value % 100:02d}"

    _, a, b, x, y, n = values
    if a == x and b == y and n == 0:
        return ""
    return f"Σ {money(x)} / {money(y)} · ≠ {n}"
