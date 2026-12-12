"""Two reviewed 1996 judgments. The Chinese HTML pages have no body."""

import hashlib
from urllib.parse import urljoin

from lxml import html

from harvest import fetch, file, norm, safe
from legacy import pdf_url
from parse import document, source

# Date, court in both languages, opening text in Portuguese, original scan.
# The first pages are 2101 (case 328) and 2461 (case 1/D/96).
CASES = {
    "14496": (
        "1996/09/23",
        "高等法院",
        "Tribunal Superior de Justiça",
        "Recurso obrigatório do MP. Agravação da pena. Imposto de justiça",
        "1ed8cc0ea3ceff27882f34b6a7902e9863849a3244860c9038f3b0041831806f",
    ),
    "14726": (
        "1996/12/09",
        "審計法院",
        "Tribunal de Contas",
        "Proc. n.º 1/D/96",
        "f76a8d16ea88fb935f48fe8348ec6c86a20eb6e7ac5bf8df837e35b8642dbc2e",
    ),
}


def item(base, lang, court):
    """Require exactly one judgment and one adjacent PDF in the court section."""
    caption = "合議庭之裁判" if lang == "cn" else "Acórdão"
    found = []
    for node in html.fromstring(source(base, lang)[0]).xpath("//ul/li"):
        label = node.getparent().getprevious()
        if label is None or norm(label.text_content()) != norm(court):
            continue
        links = node.xpath(".//a[@href]")
        pages = [
            urljoin(base, a.get("href"))
            for a in links
            if norm(a.text_content()) == norm(caption)
        ]
        scans = [u for a in links if (u := pdf_url(base, a.get("href")))]
        if (
            len(pages) == len(scans) == 1
            and safe(pages[0])
            and pages[0].endswith(".asp")
        ):
            found.append((pages[0], scans[0]))
    return found[0] if len(found) == 1 else None


def reviewed(r, download=False):
    """Require both issue indexes to agree with the reviewed original scan."""
    if r.get("id") not in CASES:
        return None
    day, cn, pt, cue, digest = CASES[r["id"]]
    lang = r["lang"]
    title = cn if lang == "cn" else pt
    caption = "合議庭之裁判" if lang == "cn" else "Acórdão"
    if (
        day not in r["issue"]
        or r["title"] not in (title, caption)
        or norm(caption) not in norm(r["summary"])
    ):
        return None
    base = r["url"].replace("_cn.asp", ".asp")
    pair = {}
    for code, office in [("cn", cn), ("pt", pt)]:
        issue = base.replace(".asp", "_cn.asp") if code == "cn" else base
        if not file(issue).is_file() or not (link := item(issue, code, office)):
            return None
        pair[code] = link
    page, scan = pair[lang]
    if pair["cn"][1] != pair["pt"][1]:
        return None
    for u in (pair["cn"][0], pair["pt"][0], scan):
        if not (fetch(u) if download else file(u).is_file()):
            return None
    if hashlib.sha256(file(scan).read_bytes()).hexdigest() != digest:
        return None
    words = norm(" ".join(document(pair["pt"][0], "pt", [])[0][:3]))
    if norm(cue) not in words or norm(pt) not in words:
        return None
    return page, scan
