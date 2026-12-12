"""Recover an edition absent at a page seam without fabricating a catalogue row."""

from collections import defaultdict
import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urljoin

from lxml import html

from catalogue import LIST, entries
from fallback import other_language
from harvest import clean, fetch, file, links, norm
from parse import source, tidy
from pdf_sources import original
from targets import inspect, published


def entry(base, lang, target, title):
    """Require one matching title link with the same complete printed serial."""
    serial = re.compile(r"\d+(?:[./-][A-Za-z0-9]+)+")
    numbers = serial.findall(title)
    if len(numbers) != 1:
        return None
    matches = []
    for a in html.fromstring(source(base, lang)[0]).xpath("//a[@href]"):
        if clean(urljoin(base, a.get("href").strip())) != target:
            continue
        name = tidy(a.text_content()).rstrip(":：")
        if serial.findall(name) != numbers:
            continue
        node = next((p for p in a.iterancestors() if p.tag in ("li", "p")), None)
        if node is None:
            continue
        text = tidy(node.text_content())
        if not text.startswith(name):
            continue
        after = node.getnext()
        if (
            node.tag == "p"
            and text.rstrip(":：") == name
            and after is not None
            and after.tag == "ul"
            and len(after) == 1
        ):
            text += " " + tidy(after.text_content())
        matches.append((name, text))
    return matches[0] if len(matches) == 1 else None


def recover(rows, download=False):
    """Verify both issue headings, dates, reciprocal links and the same original PDF."""
    issues = defaultdict(set)
    by_id = defaultdict(dict)
    taken = set()
    for r in rows:
        if r["url"]:
            issues[r["url"], r["lang"], r["issue"][-10:]].add(r["issue"])
        if r["source"]:
            taken.add(r["source"])
        if r["id"].isdigit():
            by_id[r["id"]][r["lang"]] = r
    # A partial build can be missing a resolved page whose catalogue rows
    # are already present. Never mistake that delay for a missing version.
    singles = {k for k, pair in by_id.items() if len(pair) == 1}
    if not singles:
        return
    listed_languages = {
        (r["id"], r["lang"])
        for path in LIST.glob("[cp]*[0-9]")
        for r in entries(path)
        if r["id"] in singles
    }
    for k, pair in sorted(by_id.items()):
        if len(pair) != 1:
            continue
        lang, r = next(iter(pair.items()))
        second = "pt" if lang == "cn" else "cn"
        if (k, second) in listed_languages or (k, lang) not in listed_languages:
            continue
        url, base = r["source"], r["url"]
        if r["state"] != "stored" or not base or url.lower().endswith(".pdf"):
            continue
        day = published(url, lang)
        if not day or not r["issue"].endswith(day.replace("-", "/")):
            continue
        if inspect(url, lang, r["title"], r["issue"])[0] != "matched":
            continue
        if not file(base).is_file() or links(base, lang).get(norm(r["title"])) != {url}:
            continue
        mirror = other_language(base, lang)
        dates = issues.get((mirror, second, r["issue"][-10:]), set())
        if (
            len(dates) != 1
            or not file(mirror).is_file()
            or other_language(mirror, second) != base
        ):
            continue
        issue = next(iter(dates))
        own, mark = urldefrag(url)
        peer = other_language(own, lang)
        if not peer:
            continue
        target = peer + ("#" + mark if mark else "")
        if target in taken or not (item := entry(mirror, second, target, r["title"])):
            continue
        title, summary = item
        if links(mirror, second).get(norm(title)) != {target}:
            continue
        if not (fetch(target) if download else file(target).is_file()):
            continue
        if other_language(peer, second) != own or published(target, second) != day:
            continue
        if inspect(target, second, title, issue)[:2] != ("matched", target):
            continue
        added = dict(
            id=k,
            lang=second,
            url=mirror,
            source=target,
            issue=issue,
            title=title,
            summary=summary,
            state="stored",
            via="issue-counterpart",
            locations=[],
            issue_fragment="",
        )
        pdf = original(r)
        if pdf and original(added) == pdf:
            yield added


def listed():
    for p in sorted(Path(".cache/resolved").glob("[cp]*[0-9]")):
        yield from json.loads(p.read_text())


if __name__ == "__main__":
    for row in recover(listed(), True):
        print(row["id"], row["lang"], row["title"], row["source"], flush=True)
