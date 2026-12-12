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


def adopting_links(body, contents, lang):
    """A code often links to the decree that adopted it from its own folder."""
    folder = body.rsplit("/", 1)[0].lower()
    if not folder.rsplit("/", 1)[-1].startswith("cod") or not folder.endswith(lang):
        return set()
    links = set()
    for url in [contents, body]:
        if not url:
            continue
        for a in html.fromstring(source(url, lang)[0]).xpath("//a[@href]"):
            dest = urljoin(url, a.get("href").strip())
            if not safe(dest) or urlsplit(dest).query or "#" in dest:
                continue
            path, leaf = dest.lower().rsplit("/", 1)
            if path == folder and re.fullmatch(r"(?:dec)?lei[0-9]+[a-z]?\.asp", leaf):
                links.add(dest.lower())
    return links


def adoptions(records):
    """Require the same unique adopting record and original PDF in both languages.

    The input is a sequence of (ID, language, printed title, abstract, source,
    contents page, original PDF). The case of the leaf can vary between links.
    """
    parents = {}
    codes = {}
    for k, lang, title, abstract, url, contents, pdf in records:
        if not k.isdecimal() or not url:
            continue
        if pdf and "/cod" in url.lower():
            parents.setdefault((lang, url.lower()), []).append(
                (k, title, abstract, pdf)
            )
        if not pdf and (
            contents
            or "/cod" in url.lower()
            and ("法典" in title or norm(title).startswith("codigo"))
        ):
            codes.setdefault(k, {})[lang] = (title, url, contents)

    for k, pair in sorted(codes.items()):
        if set(pair) != {"cn", "pt"} or not any(x[2] for x in pair.values()):
            continue
        matches = []
        for lang, (title, url, contents) in sorted(pair.items()):
            options = set()
            for link in adopting_links(url, contents, lang):
                for parent, name, summary, pdf in parents.get((lang, link), []):
                    prefix = name + ("核准" if lang == "cn" else " Aprova o ")
                    titles = [title]
                    if (
                        lang == "pt"
                        and title == "Código do Procedimento Administrativo"
                    ):
                        titles.append("Código de Procedimento Administrativo")
                    if parent != k and any(
                        norm(summary).startswith(norm(prefix + t)) for t in titles
                    ):
                        options.add((parent, pdf))
            if len(options) == 1:
                matches.append(next(iter(options)))
        if len(matches) == 2 and matches[0] == matches[1]:
            yield k, *matches[0]


def same_supplement(code, decree, stamp):
    """Check a code body's date against its separately verified adopting decree."""
    base = code.get("issue_url", code.get("url"))
    if not stamp or not base or base != decree.get("issue_url", decree.get("url")):
        return False
    return (
        code["lang"] == decree["lang"]
        and not code.get("issue_fragment")
        and bool(re.fullmatch(r"sup[0-9]*", decree.get("issue_fragment", "")))
        and stamp.replace("-", "/") not in code["issue"]
        and stamp.replace("-", "/") in decree["issue"]
        and bool(norm(decree["title"]))
        and norm(decree["title"]) in norm(code["summary"])
    )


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
