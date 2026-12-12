"""Follow explicit article mentions only in the host or in the Basic Law."""

from collections import defaultdict


def article_index(nodes):
    result = defaultdict(list)
    for kind, label, _, block in nodes:
        if kind == "X":
            break
        if kind in ("A", "R"):
            result[label].append(int(block))
    return dict(result)


def includes(label, number):
    """Match a printed article or a numeric query inside one explicit group."""
    if ".." not in label:
        return label == number
    first, last = label.split("..")
    return (
        number.isascii()
        and number.isdecimal()
        and int(first) <= int(number) <= int(last)
    )


def positions(index, label):
    hits = list(index.get(label, []))
    if label.isdecimal():
        for key, blocks in index.items():
            if ".." in key and includes(key, label):
                hits.extend(blocks)
    return sorted(hits)


def resolve(index, label):
    hits = positions(index, label)
    if not hits:
        return [], "outside"
    if len(hits) == 1:
        return hits, "uncertain"
    return hits, "ambiguous"


def addresses(key, lang, mentions, links, local, basic):
    for pos, target, scope in mentions:
        if scope == "self":
            yield (key, lang, pos, scope, target, key, *resolve(local, target))
    for pos, scope, target in links:
        if scope == "BL":
            yield (key, lang, pos, scope, target, "BL", *resolve(basic, target))
