"""Collect both public catalogue listings. Keep unlinked records as well."""

import html
import re
import time
from pathlib import Path

import requests

LIST = Path(".cache/list")
ROOT = "https://www.bo.dsaj.gov.mo"


def text(s):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", s)).split())


def short_title(s):
    """Historical lists often print a plain title and a comma before the abstract."""
    return re.split(r"[,，:：;；]|\s+[—–-]\s+", " ".join(s.split()), maxsplit=1)[
        0
    ].strip()


def page(path):
    s = path.read_text()
    m = re.search(r"(?:找到|Total: ) *(\d+).*?(\d+)<Text>/</Text>(\d+)", s)
    if not m:
        raise ValueError(path)
    total, n, last = map(int, m.groups())
    rows = re.findall(
        r'<td class="col-md-9">(.*?)</td>\s*<td[^>]*>(.*?)</td>', s, re.I | re.S
    )
    if len(rows) != min(100, total - (n - 1) * 100):
        raise ValueError((path, len(rows)))
    return total, n, last, rows


def collect():
    LIST.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    todo = [(lang, 1) for lang in ("cn", "pt")]
    last_time = 0
    for lang, n in todo:
        path = LIST / f"{lang}{n}"
        for attempt in range(4):
            try:
                if not path.exists():
                    time.sleep(max(0, 10.1 - (time.monotonic() - last_time)))
                    last_time = time.monotonic()
                    r = session.get(f"{ROOT}/{lang}/legis/list/a/?p={n}", timeout=40)
                    r.raise_for_status()
                    tmp = path.with_suffix(".tmp")
                    tmp.write_bytes(r.content)
                    if page(tmp)[1] != n:
                        raise ValueError(n)
                    tmp.replace(path)
                total, num, last, rows = page(path)
                if num != n:
                    raise ValueError(n)
                if n < last:
                    todo.append((lang, n + 1))
                print(path, total, num, last, flush=True)
                break
            except Exception as e:
                print(e, flush=True)
                if attempt == 3:
                    raise
                time.sleep(12 * 2**attempt)


if __name__ == "__main__":
    collect()


def entries(path):
    lang = path.name[:2]
    for i, (desc, issue) in enumerate(page(path)[3]):
        link = re.search(r"/bo/a/link/(\d+)", desc)
        issue_url = re.search("href=['\"]([^'\"]+)", issue, re.I)
        title = re.search("<a [^>]*>(.*?)</a>", desc, re.I | re.S)
        yield dict(
            lang=lang,
            id=link[1] if link else path.name + "-" + str(i + 1),
            title=text(title[1]) if title else short_title(text(desc)) or text(desc),
            summary=text(desc),
            issue=text(issue),
            url=html.unescape(issue_url[1]) if issue_url else "",
        )


def page_overlap(previous, current):
    """Collapse only a complete, numbered row repeated at a page seam."""
    fields = ("lang", "title", "summary", "issue", "url")
    if not previous or any(previous[k] != current[k] for k in fields):
        return False
    left, right = previous["id"], current["id"]
    if left.isdigit() or right.isdigit():
        return left == right
    return bool(re.search(r"\d", current["title"]))
