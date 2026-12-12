"""Keep the LegisMac status label separate from the Gazette publication."""

import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urldefrag
import harvest
from harvest import fetch, safe, file
from parse import source, tidy
from lxml import html


PT501_URL = "https://search.bo.dsaj.gov.mo/zh-mo/legismac/type/PT/number/501/70"


def linked(r):
    if r["state"] != "stored":
        # Preserve the LegisMac card for the 1935 date comparison. Its
        # different publication date excludes it from the status table.
        if (
            r.get("id") == "485"
            and r.get("issue_problem") == "wrong-date"
            and r.get("observed") == "1935-05-11"
            and r.get("listed_source")
        ):
            return linked(dict(r, state="stored", source=r["listed_source"]))
        # The Gazette selector for this entry points to a missing document.
        # Use the verified catalogue card only as metadata for this exact issue.
        if r.get("id") == "45918" and (r["lang"], r["title"], r["issue"]) in {
            ("cn", "第501/70號訓令", "《公報》第43期1970/10/24"),
            ("pt", "Portaria n.º 501/70", "B.O. n.º: 431970/10/24"),
        }:
            return PT501_URL
        return ""
    base, frag = urldefrag(r["source"])
    if base.lower().endswith(".pdf"):
        return ""
    s, anchors = source(base, r["lang"])
    if frag:
        pos = anchors.get(frag, [])
        if len(pos) != 1:
            return ""
        end = min(
            (n for locs in anchors.values() for n in locs if n > pos[0]), default=len(s)
        )
        s = s[pos[0] : end]
    candidates = set()
    for u in re.findall(
        r"""href=["'](https?://search\.bo\.dsaj\.gov\.mo/[^"']+/legismac/type/[^"']+)["']""",
        s[:45000],
        re.I,
    ):
        u = u.replace("http://", "https://")
        if not safe(u):
            continue
        serial = u.split("/number/")[-1].strip("/").lower()
        if re.search(r"(?<!\d)" + re.escape(serial) + r"(?![\d/])", r["title"].lower()):
            candidates.add(u)
    # LegisMac describes a single instrument. Resolve the same linked identifier
    # once, retaining its source language so translated labels are never inferred.
    return (
        next(iter(candidates)).replace("/pt-mo/", "/zh-mo/")
        if len(candidates) == 1
        else ""
    )


def read_status(b):
    tree = html.fromstring(b.decode("utf8", "replace"))
    fields = {}
    for div in tree.xpath('//div[contains(@class,"list-title")]'):
        if div.getnext() is not None:
            fields[tidy(div.text_content())] = tidy(div.getnext().text_content())
    return [
        fields.get(a) or fields.get(b) or ""
        for a, b in [
            ("類別及編號", "Tipo e N.º"),
            ("公佈日期", "Data"),
            ("生效狀況", "Situação"),
        ]
    ]


def resolve_label(url):
    # Prefer the Chinese record. Where it is unavailable, consult the official
    # Portuguese edition of that identifier and retain its label verbatim.
    other = url.replace("/zh-mo/", "/pt-mo/")
    order = (
        (other, url)
        if file(other).exists() and not file(url).exists()
        else (url, other)
    )
    for candidate in order:
        if fetch(candidate):
            body = file(candidate).read_bytes()
            fields = read_status(body)
            if url == PT501_URL and not (
                fields[0] in {"訓令 (PT) 501/70", "PT 501/70"}
                and fields[1] == "1970-10-24"
                and b"/documents/LE0000045918/page?" in body
            ):
                continue
            if fields[0] and fields[2]:
                return [candidate, *fields]
    return None


def run(watch):
    dest = Path(".cache/status")
    dest.mkdir(exist_ok=True)
    # Use a fixed revision for the lifetime of a worker. A subsequent pass
    # can then detect rules edited while a long harvest was in progress.
    rules_changed = max(
        p.stat().st_mtime_ns
        for p in (Path(__file__), Path(__file__).with_name("parse.py"))
    )
    harvest.INTERVAL = 0.39
    previous = {}
    with ThreadPoolExecutor(2) as pool:
        while True:
            paths = sorted(
                (p for p in Path(".cache/resolved").glob("*") if p.name[2:].isdigit()),
                key=lambda p: int(p.name[2:]),
            )
            for path in paths:
                out = dest / path.name
                pending = harvest.pending_partition(path, out, rules_changed)
                if pending is None:
                    continue
                stamp, rows = pending
                urls = {r["id"]: linked(r) for r in rows}
                urls = {k: u for k, u in urls.items() if u}
                unique = sorted(set(urls.values()))
                missing = [u for u in unique if u not in previous]
                previous.update(zip(missing, pool.map(resolve_label, missing)))
                result = {k: previous[u] for k, u in urls.items() if previous[u]}
                harvest.save_partition(out, stamp, result)
                print(path.name, len(urls), len(result), flush=True)
            if not watch or Path(".cache/resolve.done").exists():
                break
            time.sleep(15)


if __name__ == "__main__":
    run("--watch" in sys.argv)


def classify(label):
    """Classify the publisher's label. No decision about effect on a given day."""
    if label.startswith("Parcialmente em vigor"):
        return "partial"
    if label.startswith(("Revogado", "Revogada")):
        return "repealed"
    if label.startswith(
        (
            "Não vigente",
            "Não está em vigor",
            "Não vigora",
            "Caducado",
            "Caducada",
            "Não em vigor",
        )
    ):
        return "ceased"
    if label.startswith("Em vigor"):
        return "in_force_label"
    if label.startswith(("部份", "部分")):
        return "partial"
    if label.startswith(("已廢止", "廢止", "被廢止", "明示廢止", "默示廢止")):
        return "repealed"
    if label.startswith(("不生效", "失效", "已失效", "終止生效")):
        return "ceased"
    if label.startswith("生效"):
        return "in_force_label"
    if label.startswith(("尚未", "未生效")):
        return "pending"
    if label == "具時效性":
        return "time_bound"
    return "other" if label else "unknown"


def diploma_code(url):
    m = re.search(r"/type/([^/]+)/number/(\d+)/(\d+)(?:/M)?$", url, re.I)
    if not m:
        return ""
    return f"{m[1].lower()}-{int(m[2])}-{m[3]}"


def status_table(pairs, aliases=None):
    aliases = aliases or {}
    candidates = {}
    for part in sorted(Path(".cache/status").glob("[cp]*[0-9]")):
        for key, record in json.loads(part.read_text()).items():
            key = aliases.get(key, key)
            if key not in pairs:
                continue
            url, title, date, label = record
            # Require a matching official type and serial. A missing date is not
            # inferred from nearby rows on the listing.
            serial = url.split("/number/")[-1]
            if not title.lower().endswith(" " + serial.lower()):
                continue
            if date and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
                issue = pairs[key].get("cn", pairs[key].get("pt"))["issue"]
                m = re.search(r"\d{4}/\d\d/\d\d", issue)
                if m and date != m[0].replace("/", "-"):
                    continue
            candidates.setdefault(key, {})[url] = record
    return {k: next(iter(v.values())) for k, v in candidates.items() if len(v) == 1}
