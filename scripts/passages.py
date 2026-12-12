"""Compare the visible article numbers within aligned articles, including repeats."""

from bisect import bisect_right
from collections import Counter


def align(index, mentions):
    """Use only unambiguous, pre-annex labels, preserving their printed order."""
    if any(len(hits) != 1 for hits in index.values()):
        return {}
    labels = list(index)
    starts = [hits[0] for hits in index.values()]
    groups = {n: [] for n in labels}
    for pos, target, scope in mentions:
        if scope not in ("mention", "self"):
            continue
        i = bisect_right(starts, pos) - 1
        if i >= 0 and pos != starts[i]:
            groups[labels[i]].append((pos, target))
    return groups


def encode(values):
    return ",".join(f"{pos}:{label}" for pos, label in values)


def comparable(cn, pt):
    """Do not infer a translation from the ordinal positions of paragraphs."""
    if list(cn) != list(pt):
        return
    for article, left in cn.items():
        right = pt[article]
        if left and len(left) == len(right):
            yield article, encode(left), encode(right)


def substitution(cn, pt):
    """Cancel matching occurrences. Flag just one unmatched label on each side."""

    def counts(s):
        return Counter(item.split(":")[1] for item in s.split(","))

    left, right = counts(cn), counts(pt)
    a = list((left - right).elements())
    b = list((right - left).elements())
    return (a[0], b[0]) if len(a) == len(b) == 1 else None


def observation(article, a, b):
    return f"§{article} · {a} / {b}"
