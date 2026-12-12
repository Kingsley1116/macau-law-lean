"""Resolve each listing against its Gazette issue. Fetch shared pages once."""

import hashlib
import json
import os
import re
import sys
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

import requests
from catalogue import LIST, entries
from lxml import etree, html

BASE = "https://bo.dsaj.gov.mo"
BASIC = {l: f"{BASE}/bo/i/1999/leibasica{l}/default.asp" for l in ("cn", "pt")}
CACHE = Path(".cache/files")


def key(url):
    return hashlib.sha256(urldefrag(url).url.encode()).hexdigest()


def file(url):
    k = key(url)
    return CACHE / k[:2] / k


def decode(b, lang):
    m = re.search(rb'charset\s*=\s*["\']?([\w-]+)', b[:3000], re.I)
    enc = m[1].lower().decode() if m else ""
    if enc in ("utf-8", "utf8"):
        return b.decode("utf8", "replace")
    if enc in ("big5", "big-5", "big5-hkscs") or (not enc and lang == "cn"):
        try:
            return b.decode("cp950")
        except UnicodeDecodeError:
            return b.decode("big5hkscs", "replace")
    return b.decode("cp1252", "replace")


def clean(url):
    return (
        url.replace("http://bo.dsaj.gov.mo/", "https://bo.dsaj.gov.mo/")
        .replace("https://bo.io.gov.mo/", "https://bo.dsaj.gov.mo/")
        .replace("http://bo.io.gov.mo/", "https://bo.dsaj.gov.mo/")
    )


def safe(url):
    p = urlsplit(url)
    if p.netloc == "search.bo.dsaj.gov.mo":
        return bool(
            p.scheme == "https"
            and re.fullmatch(
                r"/(zh|pt)-mo/legismac/type/[A-Za-z0-9_-]+/number/[A-Za-z0-9/._-]+",
                p.path,
            )
            and ".." not in p.path
        )
    return (
        p.scheme == "https"
        and p.netloc in ("bo.dsaj.gov.mo", "images.bo.dsaj.gov.mo")
        and p.path.startswith(("/bo/", "//bo/", "/BO/"))
    )


local = threading.local()
lock = threading.Lock()
last = 0
INTERVAL = 0.51


def error_page(data):
    return bool(
        re.search(
            rb"<title[^>]*>\s*(?:Firewall Captcha Authentication|Access Denied|"
            rb"Service Unavailable|Error\b|40[134]\b|50[0234]\b)",
            data[:8192],
            re.I,
        )
    )


def refresh(url, raw):
    """Read one explicit, immediate HTML redirect on a small Gazette page."""
    if (
        len(raw) > 2048
        or not url.startswith(BASE + "/bo/")
        or b"refresh" not in raw.lower()
    ):
        return ""
    if "#" in url or b"<script" in raw.lower() or error_page(raw):
        return ""
    try:
        tags = [
            a
            for a in html.fromstring(raw).xpath("//meta[@http-equiv]")
            if a.get("http-equiv", "").lower() == "refresh"
        ]
    except (ValueError, etree.ParserError):
        return ""
    if len(tags) != 1:
        return ""
    m = re.fullmatch(
        r"0\s*;\s*URL\s*=\s*([^\s]+)", tags[0].get("content", "").strip(), re.I
    )
    if not m:
        return ""
    dest = clean(urljoin(url, m[1]))
    if (
        not safe(dest)
        or not dest.startswith(BASE + "/bo/")
        or urlsplit(dest).query
        or urldefrag(dest).url == url
    ):
        return ""
    return dest


def fetch(url):
    global last
    url = urldefrag(url).url
    path = file(url)
    if path.exists():
        return True
    if not safe(url):
        return False
    if not hasattr(local, "http"):
        local.http = requests.Session()
    for attempt in range(3):
        with lock:
            time.sleep(max(0, last + INTERVAL - time.monotonic()))
            last = time.monotonic()
        try:
            r = local.http.get(url, timeout=35)
            if r.status_code in (403, 404, 410):
                return False
            if r.status_code == 429:
                wait = r.headers.get("Retry-After", "")
                with lock:
                    last = time.monotonic() + max(
                        120, int(wait) if wait.isdigit() else 0
                    )
            r.raise_for_status()
            if not safe(r.url) or (
                len(r.content) < 200 and not refresh(url, r.content)
            ):
                return False
            if url.lower().endswith(".pdf"):
                if not r.content.startswith(b"%PDF"):
                    return False
            elif not re.search(rb"<html|<!doctype", r.content[:3000], re.I):
                return False
            elif error_page(r.content):
                print("Server interstitial, skipped:", url, flush=True)
                with lock:
                    last = time.monotonic() + 300
                return False
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.part")
            tmp.write_bytes(r.content)
            tmp.replace(path)
            return True
        except requests.RequestException as e:
            print(url, e, flush=True)
            if isinstance(e, requests.ConnectionError):
                with lock:
                    last = max(last, time.monotonic() + 30 * 2**attempt)
            time.sleep(2**attempt)
    return False


def norm(s):
    s = s.replace("°", "º")
    return re.sub(
        r"[^a-z0-9\u3400-\u9fff]", "", unicodedata.normalize("NFKD", s.lower())
    )


def links(url, lang):
    tree = html.fromstring(decode(file(url).read_bytes(), lang))
    found = {}
    for a in tree.xpath("//a[@href]"):
        title = norm(a.text_content())
        dest = clean(urljoin(url, a.get("href").strip()))
        if not title or not safe(dest) or dest == url:
            continue
        found.setdefault(title, set()).add(dest)
    return found


def resolve(path, pool):
    rows = list(entries(path))
    issues = {urldefrag(clean(r["url"])).url for r in rows if r["url"]}
    tables = {
        u: links(u, path.name[:2])
        for u, ok in zip(sorted(issues), pool.map(fetch, sorted(issues)))
        if ok
    }
    for r in rows:
        r["url"] = urldefrag(clean(r["url"])).url
        choices = tables.get(r["url"], {}).get(norm(r["title"]), set())
        r["source"] = next(iter(choices)) if len(choices) == 1 else ""
        r["state"] = "ambiguous" if choices else "unresolved"
    urls = sorted({urldefrag(r["source"]).url for r in rows if r["source"]})
    status = dict(zip(urls, pool.map(fetch, urls)))
    for r in rows:
        if r["source"]:
            r["state"] = (
                "stored" if status[urldefrag(r["source"]).url] else "unavailable"
            )
    return rows


def pending_partition(path, out, rules_changed=0):
    """Rebuild on newer resolution data or updated metadata extraction rules."""
    stamp = max(path.stat().st_mtime_ns, rules_changed)
    try:
        if out.stat().st_mtime_ns >= stamp:
            return None
    except FileNotFoundError:
        pass
    # Read after the timestamp. A racing repair can only cause another pass.
    return stamp, json.loads(path.read_text())


def save_partition(out, stamp, result):
    """Keep the source timestamp even when a network request takes minutes."""
    tmp = out.with_suffix(".part")
    tmp.write_text(json.dumps(result, ensure_ascii=False))
    os.utime(tmp, ns=(stamp, stamp))
    tmp.replace(out)


def run(watch):
    out = Path(".cache/resolved")
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        for url in BASIC.values():
            assert fetch(url), url
        while True:
            paths = sorted(
                (p for p in LIST.glob("*") if p.name[2:].isdigit()),
                key=lambda p: int(p.name[2:]),
            )
            for path in paths:
                dest = out / path.name
                if dest.exists():
                    continue
                rows = resolve(path, pool)
                tmp = dest.with_suffix(".part")
                tmp.write_text(json.dumps(rows, ensure_ascii=False))
                tmp.replace(dest)
                print(
                    path,
                    len(rows),
                    sum(r["state"] == "stored" for r in rows),
                    flush=True,
                )
            if (
                not watch
                or (LIST / "complete").exists()
                and len(paths) == len(list(LIST.glob("[cp]*[0-9]")))
            ):
                break
            time.sleep(3)


if __name__ == "__main__":
    run("--watch" in sys.argv)
