"""Follow explicit article mentions only in the host or in the Basic Law."""

from collections import defaultdict


def article_index(nodes):
    result = defaultdict(list)
    for kind, label, _, block in nodes:
        if kind == "X":
            break
        if kind == "A":
            result[label].append(int(block))
    return dict(result)


def resolve(index, label):
    hits = index.get(label, [])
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
