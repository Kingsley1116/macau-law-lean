"""Resolve Gazette code contents pages to their uniquely linked article text."""

import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urljoin, urlsplit

from lxml import html

from harvest import fetch, file, norm, safe
from parse import document, heading, source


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
    blocks, _, state = document(dest, lang, [])
    if state not in {"html", "encoding"} or not any(
        norm(b) == name for b in blocks[:12]
    ):
        return ""
    if not any(heading(b) == ("A", "1") for b in blocks):
        return ""
    return dest


def collect():
    for part in sorted(Path(".cache/resolved").glob("[cp]*[0-9]")):
        for r in json.loads(part.read_text()):
            if target := code_page(r, download=True):
                print(r["id"], r["lang"], r["source"], target, flush=True)


if __name__ == "__main__":
    collect()
