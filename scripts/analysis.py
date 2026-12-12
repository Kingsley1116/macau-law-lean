"""Conservative textual indicators. Candidates are not legal conclusions."""

import re
from collections import Counter, defaultdict

from addresses import includes
from parse import (
    FOOTNOTES,
    INLINE_CN,
    INLINE_PT,
    NAVIGATION_PT,
    annex_start,
    article_digits,
    fold,
    number,
    numerals,
    quotations,
    zhdigits,
)

# Keep explicit article numbers together so a shared scope binds all of them.
# In a printed range only the endpoints are mentioned. Never invent inner terms.
CN_ITEM = (
    rf"({numerals})(?:\s*[-－]\s*([A-Za-z]+))?條"
    rf"(?:之([{zhdigits}]+)|\s*[-－]\s*([A-Za-z]+)"
    # Some older texts write 第十五條A. Exclude paragraph letters like 條A及B項.
    rf"|([A-Z])(?=、第|，(?:第|條文|內容)|及(?:第|{numerals}月)|$))?"
)
ADJACENT = re.compile(rf"(?:第{numerals}條){{2,}}")
CN_ELIDED = rf"(?:{numerals}[至和及、或]第?)*"
CN_REF = re.compile(rf"{CN_ITEM}|({numerals})(?=[至和及、或])")
CN_PART = rf"(?:第{numerals}[款項](?:[及、至或]第{numerals}[款項])*)?"
CN_SEQUENCE = re.compile(
    rf"第{CN_ELIDED}{CN_ITEM}(?:{CN_PART}(?:[和及、至或與]|，?以及)第?{CN_ELIDED}{CN_ITEM})*"
)
PT_ITEM = (
    r"(\d+)(?:[-–]([a-z]+))?\.?[º°o]"
    r"(?:[-–]([a-z]+)|\s*[-–]\s*([a-z])(?=[,;.:)\]*]|$|\s+d[ao]\b))?"
)
PT_GROUP = re.compile(PT_ITEM, re.I)
PT_PART = r"(?:(?:n?os?\s+)?n\.(?:os?|ºs?)\s+\d+(?:\s+(?:a|e)\s+\d+)*\s+do\s+)?"
PT_SEQUENCE = re.compile(
    rf"\bartigos?\s+{PT_ITEM}(?:(?:,\s*|\s+(?:e|ou|a)\s+){PT_PART}(?:os?\s+)?(?:artigos?\s+)?{PT_ITEM})*"
    r"|\bartigo\s+(?P<plain>\d+)(?=\s+d[ao]\s)",
    re.I,
)
TARGET = re.compile(r"#a(\d+)$", re.I)
TERM = re.compile(
    r"^[（(]?[^“「«]{0,12}[“「«]([^”」»]{2,60})[”」»]\s*(?:[，,：:]|是指|指|significa\b|designa\b)"
)
CN_TIME = re.compile(
    rf"({numerals})(?:個)?(工作日|小時|日|天|月|年)(?:以?內|前|後|屆滿|為限)"
)
PT_TIME = re.compile(r"\b(\d+)\s+(dias uteis|dias?|meses|mes|anos?|horas?)\b")
CN_RATE = re.compile(rf"百分之({numerals}(?:點[{zhdigits}]+)?)")
RATE = re.compile(r"(?<![\d.])(\d+(?:[.,]\d+)?)\s*[%％]")
MONEY = re.compile(r"\$\s*([0-9]+(?:[ ,.]\d{3})*)(?:[.,](\d\d))?")
CN_CASH = re.compile(rf"澳門元({numerals})元")
PT_CASH = re.compile(r"\b(\d+(?:[ .]\d{3})*)\s+patacas\b")
UNITS = {
    "工作日": "wd",
    "日": "d",
    "天": "d",
    "小時": "h",
    "年": "y",
    "月": "m",
    "dias uteis": "wd",
    "dia": "d",
    "dias": "d",
    "mes": "m",
    "meses": "m",
    "ano": "y",
    "anos": "y",
    "hora": "h",
    "horas": "h",
}


def decimal_token(s):
    integer, _, fraction = s.replace(",", ".").partition(".")
    tail = fraction.rstrip("0")
    return (integer.lstrip("0") or "0") + (("." + tail) if tail else "")


def rates(t):
    for m in RATE.finditer(t):
        yield decimal_token(m[1])
    for m in CN_RATE.finditer(t):
        whole, _, frac = m[1].partition("點")
        yield decimal_token(
            str(number(whole))
            + ("." + "".join(str(number(x)) for x in frac) if frac else "")
        )


def cash(t, lang):
    for m in MONEY.finditer(t):
        yield re.sub(r"\D", "", m[1]) + ("." + m[2] if m[2] and m[2] != "00" else "")
    if "$" not in t:
        if lang == "cn":
            for m in CN_CASH.finditer(t):
                yield str(number(m[1]))
        else:
            for m in PT_CASH.finditer(t):
                yield re.sub(r"\D", "", m[1])


def contains_term(label, body):
    if re.search(r"[\u3400-\u9fff]", label):
        return label in body
    # Avoid treating a code such as 1C as a mention inside the longer code 1C4.
    # A simple final -s is allowed in Portuguese words, without stemming.
    words = [
        re.escape(w)
        + (r"s?" if w.isalpha() and len(w) > 3 and not w.endswith("s") else "")
        for w in label.split()
    ]
    return bool(words) and bool(
        re.search(r"(?<!\w)" + r"\s+".join(words) + r"(?!\w)", body, re.I)
    )


def definition_edges(blocks):
    defs = {}
    ambiguous = set()
    for i, t in enumerate(blocks, 1):
        if m := TERM.match(t):
            label = m[1].strip()
            if label in defs:
                ambiguous.add(label)
            defs[label] = (i, t[m.end() :])
    # A repeated definition may have changed scope in a treaty or annex.
    for k in ambiguous:
        del defs[k]
    if len(defs) > 500:
        return []
    return [
        (a, b, i, j)
        for a, (i, text) in defs.items()
        for b, (j, _) in defs.items()
        if a != b and contains_term(b, text)
    ]


def mutual(edges):
    pairs = {(i, j) for a, b, i, j in edges}
    return [(a, b, i, j) for a, b, i, j in edges if a < b and (j, i) in pairs]


def terms(blocks):
    return mutual(definition_edges(blocks))


# Only a direct reference to this numbered regulation. In particular, an
# occurrence like "número 11 do Apêndice 4.º" is not an article-11 lookup.
REGULATION_NUMBER = re.compile(r"\bnumero (\d+) deste regulamento\b")


def refs(s, lang, numbered=False):
    if lang == "cn":
        s = article_digits(s)
    if numbered:
        for m in REGULATION_NUMBER.finditer(s):
            yield m, m[1]
    sequence, token = (CN_SEQUENCE, CN_REF) if lang == "cn" else (PT_SEQUENCE, PT_GROUP)
    for group in sequence.finditer(s):
        if lang == "pt" and group["plain"]:
            yield group, group["plain"]
            continue
        for m in token.finditer(s, group.start(), group.end()):
            if lang == "cn":
                letter = m[2] or m[4] or m[5]
                target = str(number(m[1] or m[6])) + (
                    "-" + str(number(m[3]))
                    if m[3]
                    else "-" + letter.upper()
                    if letter
                    else ""
                )
            else:
                letter = m[2] or m[3] or m[4]
                target = m[1] + ("-" + letter.upper() if letter else "")
            yield group, target


def inline_quote(t, pos, lang):
    delimiters = [("«", "»")] if lang == "pt" else [("“", "”"), ("「", "」")]
    return any(
        t.count(left, 0, pos) > t.count(right, 0, pos) for left, right in delimiters
    )


def metrics(blocks, lang, nodes, links, basic=False, edges=None):
    quoted = set(quotations(blocks))
    targets = defaultdict(list)
    limit = annex_start(nodes, blocks)
    numbered = (
        lang == "pt"
        and blocks[1:3] == NAVIGATION_PT
        and bool(nodes)
        and nodes[0][:2] == ("A", "1")
    )
    articles = Counter(label for k, label, p, i in nodes if k == "A" and i < limit)
    issues = []
    addresses = []
    explicit = []
    heading_positions = {i for k, _, _, i in nodes if k == "A"}
    grouped = {i: label for k, label, _, i in nodes if k == "R"}
    ranges = [label for pos, label in grouped.items() if pos < limit]
    inactive = set()
    for j, (k, label, p, i) in enumerate(nodes):
        if k != "A" or i >= limit:
            continue
        if articles[label] > 1:
            issues.append(("duplicate", i, label))
        snippet = " ".join(blocks[i : i + 2])
        if re.search(
            r"^.{0,36}(?:〔廢止〕|\[Revogad[oa]\]|\(Revogad[oa]\))", snippet, re.I
        ):
            inactive.add(label)
    spans = [(int(x), int(x)) for x in articles if x.isdigit()]
    spans.extend(tuple(map(int, x.split(".."))) for x in ranges)
    end = 0
    for a, b in sorted(spans):
        if end and a > end + 1:
            issues.append(("gap", 0, f"{end}…{a}"))
        end = max(end, b)
    for i, block in enumerate(blocks, 1):
        if len(block) > 200000 or i in grouped:
            continue
        t = fold(block) if lang == "pt" else article_digits(block)
        if lang == "cn" and "條第" in t:
            issues.extend(
                ("adjacent", i, block[match.start() : match.end()])
                for match in ADJACENT.finditer(t)
            )
        for m, target in refs(t, lang, numbered and i < limit):
            if (
                i in heading_positions
                and not t[: m.start()].strip("\x04 ")
                and FOOTNOTES.fullmatch(t[m.end() :])
            ):
                continue
            if m[0] == t or (
                not m.start()
                and (INLINE_PT.match(block) if lang == "pt" else INLINE_CN.match(t))
            ):
                continue
            scope = "mention"
            if basic:
                scope = (
                    "self"
                    if "憲法" not in block
                    and "constituiçao da republica" not in t
                    and "constituicao da republica" not in t
                    else "external"
                )
            elif m.re is REGULATION_NUMBER:
                scope = "self"
            elif lang == "cn" and re.search(
                r"(?<![基根])本(?:法[律令典]?|行政法規|規章)$", t[: m.start()]
            ):
                scope = "self"
            elif lang == "pt" and re.match(
                r"\s+d[ao] presente (lei|regulamento|decreto-lei|codigo)\b",
                t[m.end() :],
            ):
                scope = "self"
            if i >= limit:
                scope = "annex"
            if i in quoted or (scope == "self" and inline_quote(t, m.start(), lang)):
                scope = "quoted"
            addresses.append((i, target, scope))
            if scope == "self":
                targets["self"].append(target)
                note = any(includes(span, target) for span in ranges)
                if not articles[target] and not note:
                    issues.append(("absent", i, target))
                elif note or target in inactive:
                    issues.append(("inactive", i, target))
        if basic or i >= limit or i in quoted:
            continue
        targets["rate"].extend(rates(t))
        targets["money"].extend(cash(t, lang))
        for m in (CN_TIME if lang == "cn" else PT_TIME).finditer(t):
            if len(m[1]) > 8:
                continue
            count = number(m[1])
            if m[2] in ("年", "anos") and count > 1000:
                continue
            targets["time"].append(str(count) + UNITS[m[2]])
    for i, label, url in links:
        m = TARGET.search(url)
        if m and "leibasica" in url.lower():
            values = [v for _, v in refs(label, lang)]
            if lang == "pt" and not values:
                values = [x[1] for x in PT_GROUP.finditer(label)]
            targets["basic"].append(m[1])
            explicit.append((i, "BL", m[1]))
            if int(m[1]) not in range(1, 146):
                issues.append(("basic-absent", i, m[1]))
            if len(values) == 1 and values[0] != m[1]:
                issues.append(("link", i, values[0] + "→" + m[1]))
        elif "/isapi/go.asp?d=" in url.lower():
            ref = (
                url.split("=", 1)[-1]
                .split("#")[0]
                .lower()
                .removesuffix("cn")
                .removesuffix("pt")
            )
            # Preserve the raw href in the archive. A stray quote (14754),
            # nested URL or missing identifier is not a diploma code.
            if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*", ref):
                continue
            explicit.append((i, "D", ref))
            targets["diploma"].append(ref)
    for a, b, i, j in mutual(edges if edges is not None else definition_edges(blocks)):
        issues.append(("cycle", i, f"{a}↔{b} @{j}"))
    return targets, addresses, explicit, issues


KINDS = ("self", "basic", "diploma", "time", "rate", "money")


def compare(a, b):
    for kind in KINDS:
        left, right = set(a.get(kind, [])), set(b.get(kind, []))
        if left and right and left != right:
            yield kind, sorted(left - right), sorted(right - left)
