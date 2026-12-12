"""Resolve Gazette code contents pages to their uniquely linked article text."""

import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urljoin, urlsplit

from lxml import html

from fallback import other_language, save_rows
from targets import inspect
from harvest import fetch, file, norm, safe
from parse import document, heading, source, structure


def linked_body(url, lang, content):
    """Only the same code, edition folder and language. No inferred filename."""
    path = urlsplit(url).path
    folder, name = path.rsplit("/", 1)
    root = folder.rsplit("/", 1)[-1].lower()
    if not root.startswith("cod") or not root.endswith(lang):
        return ""
    if name and not re.fullmatch(r"(?:default|index|indice(?:_art)?)\.asp", name, re.I):
        return ""
    stem = root[:-2]
    links = set()
    for a in html.fromstring(content).xpath("//a[@href]"):
        dest = urldefrag(urljoin(url, a.get("href").strip())).url
        if not safe(dest) or urlsplit(dest).query:
            continue
        base, leaf = dest.rsplit("/", 1)
        if base.lower() != url.rsplit("/", 1)[0].lower():
            continue
        if re.fullmatch(re.escape(stem) + r"\d+\.asp", leaf, re.I):
            links.add(dest)
    return next(iter(links)) if len(links) == 1 else ""


def code_page(record, download=False):
    if record["state"] != "stored":
        return ""
    lang = record["lang"]
    name = norm(record["title"])
    if not ("法典" in name or name.startswith("codigo")):
        return ""
    origin = record["source"]
    if "#" in origin or "/cod" not in origin.lower() or origin.lower().endswith(".pdf"):
        return ""
    dest = linked_body(origin, lang, source(origin, lang)[0])
    if not dest or not (fetch(dest) if download else file(dest).is_file()):
        return ""
    return dest if is_body(dest, lang, name) else ""


def is_body(dest, lang, name):
    blocks, _, state = document(dest, lang, [])
    return (
        state in {"html", "encoding"}
        and any(norm(b) == name for b in blocks[:12])
        and any(heading(b) == ("A", "1") for b in blocks)
    )


def paired_body(source_url, lang, title, issue, download=False):
    """A missing contents page need not preclude a bidirectional link in the code itself."""
    other = "pt" if lang == "cn" else "cn"
    url = other_language(source_url, other)
    if not url or "#" in source_url:
        return ""
    source_dir, source_leaf = source_url.lower().rsplit("/", 1)
    dest_dir, dest_leaf = url.lower().rsplit("/", 1)
    if not (
        source_dir.endswith(other)
        and dest_dir == source_dir[:-2] + lang
        and re.fullmatch(r"cod[a-z0-9]+\d+\.asp", source_leaf)
        and dest_leaf == source_leaf
    ):
        return ""
    if not (fetch(url) if download else file(url).exists()):
        return ""
    if other_language(url, lang).lower() != source_url.lower() or not is_body(
        url, lang, norm(title)
    ):
        return ""
    if inspect(url, lang, title, issue)[1] != url:
        return ""

    def numbers(u, l):
        return [n for k, n, *_ in structure(document(u, l, [])[0]) if k == "A"]

    left = numbers(source_url, other)
    if len(left) < 2 or left != numbers(url, lang):
        return ""
    return url


def collect():
    found = {}
    missing = {}
    for part in sorted(Path(".cache/resolved").glob("[cp]*[0-9]")):
        rows = json.loads(part.read_text())
        for r in rows:
            if not r["id"].isdigit():
                continue
            if target := code_page(r, download=True):
                found[r["id"], r["lang"]] = target
                print(r["id"], r["lang"], r["source"], target, flush=True)
            elif r["state"] != "stored" and (
                "法典" in r["title"] or norm(r["title"]).startswith("codigo")
            ):
                missing[part] = rows
    for part, rows in missing.items():
        changed = False
        for r in rows:
            if r["state"] == "stored":
                continue
            other = "pt" if r["lang"] == "cn" else "cn"
            body = found.get((r["id"], other))
            if not body:
                continue
            url = paired_body(body, r["lang"], r["title"], r["issue"], download=True)
            if url:
                if r["source"]:
                    r["unavailable_url"] = r["source"]
                r.update(state="stored", source=url, via="paired-code")
                print(r["id"], r["lang"], "paired", url, flush=True)
                changed = True
        if changed:
            save_rows(part, rows)


if __name__ == "__main__":
    collect()
