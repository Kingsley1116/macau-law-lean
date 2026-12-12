"""Validate small HTML redirects and reviewed historical catalogue destinations."""

import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urldefrag, urljoin

from lxml import html

from fallback import by_abstract, issue_links, other_language, save_rows
from harvest import fetch, file, norm, refresh
from legacy import pdf_url
from judgments import CASES, reviewed as judgment
from parse import document, source, EXTRACT_PAGE
from pdf_sources import original
from targets import inspect, published


def follow(page, record, download=False):
    """A redirect page is not a document. Check its explicitly linked target."""
    raw = file(page)
    if not raw.is_file() or raw.stat().st_size > 2048:
        return ""
    dest = refresh(page, raw.read_bytes())
    if not dest or not (fetch(dest) if download else file(dest).is_file()):
        return ""
    lang, title = record["lang"], record["title"]
    outcome, choice, _ = inspect(dest, lang, title, record["issue"])
    if choice != dest:
        return ""
    blocks, _, status = document(dest, lang, [])
    if status == "no-version" and lang == "cn" and outcome == "matched":
        # A dated notice that explicitly links to the Portuguese edition is
        # a valid destination. Its missing translation contributes no text.
        day = published(dest, lang)
        other = other_language(urldefrag(dest).url, lang)
        if day and day.replace("-", "/") in record["issue"] and other:
            return dest
        return ""
    if status not in ("html", "encoding") or len(blocks) < 2:
        return ""
    if outcome == "matched":
        return dest
    if record["id"] == "16165" and outcome == "unconfirmed":
        return notice_1998(record, dest, blocks)
    # The Portuguese heading of the Constitution includes its adoption date.
    if lang == "pt" and record["id"] == "45749" and outcome == "unconfirmed":
        inserted = norm("de 4 de Dezembro de 1982")
        if any(norm(x).replace(inserted, "", 1) == norm(title) for x in blocks[:5]):
            return dest
    return ""


def notice_1998(record, dest, blocks):
    """A numbered order redirects to a dated departmental notice, with no number in its heading."""
    lang, base = record["lang"], record["url"]
    if "1998/09/02" not in record["issue"] or "4/SSM/98" not in record["title"]:
        return ""
    if lang == "cn":
        day, office = "一九九八年九月二日", "衛生司布告"
        subject, opening = "中藥房專售的中藥材表", "中藥房專門出售之中藥材表"
    else:
        day, office = "2 de Setembro de 1998", "Serviços de Saúde"
        subject = opening = (
            "drogas tradicionais de venda exclusiva nas farmácias chinesas"
        )
    if norm(subject) not in norm(record["summary"]) or norm(opening) not in norm(
        blocks[0]
    ):
        return ""
    page, fragment = urldefrag(dest)
    if not base or not file(base).is_file() or fragment != "ss2":
        return ""
    title = html.fromstring(source(page, lang)[0])
    heads = title.xpath("//h3//a[@name='ss2']")
    if (
        not any(norm(day) in norm(t.text_content()) for t in title.xpath("//h2"))
        or len(heads) != 1
        or norm(heads[0].text_content()) != norm(office)
    ):
        return ""
    # The dated issue points to exactly the same fragment as the redirect.
    issue = html.fromstring(source(base, lang)[0])
    items = [
        a for a in issue.xpath("//li//a[@href]") if urljoin(base, a.get("href")) == dest
    ]
    return dest if len(items) == 1 else ""


def correction_anchor(r, old):
    """A department heading may precede multiple separately named notices."""
    base, frag = urldefrag(old)
    if not (
        EXTRACT_PAGE.search(base)
        and frag.isalpha()
        and file(base).is_file()
        and norm(r["title"]) in ("更正", "rectificacao")
    ):
        return ""
    lang = r["lang"]
    markers = source(base, lang)[1]
    if len(markers.get(frag, [])) != 1:
        return ""
    # Require every order number common to the two abstracts. The Portuguese
    # summary for 154/2001 also mentions issue 29/2001.
    numbers = set(re.findall(r"\b[0-9]+/[0-9]{4}\b", r["summary"], re.ASCII))
    if r["id"] == "19719" and lang == "pt":
        numbers.discard("29/2001")
    if not numbers:
        return ""
    matches = []
    for name, positions in markers.items():
        if len(positions) != 1 or not re.fullmatch(re.escape(frag) + r"[0-9]+", name):
            continue
        if positions[0] <= markers[frag][0]:
            continue
        target = base + "#" + name
        blocks, _, state = document(target, lang, [])
        if (
            state == "html"
            and blocks
            and norm(blocks[0]) in ("更正", "rectificacao", "rectificacoes")
            and numbers
            <= set(re.findall(r"\b[0-9]+/[0-9]{4}\b", " ".join(blocks), re.ASCII))
        ):
            matches.append(target)
    return matches[0] if len(matches) == 1 else ""


def correction(r, old):
    """The 2002 index lists an agency's notice under its department heading."""
    lang = r["lang"]
    cn = lang == "cn"
    if not (
        r["id"] == "20405"
        and "2002/03/13" in r["issue"]
        and norm(r["title"]) == ("更正" if cn else "rectificacao")
        and old.endswith("#ccc")
    ):
        return ""
    office = "廉政公署佈告" if cn else "Comissariado contra a Corrupção"
    dest = urldefrag(old).url + "#ccac"
    if issue_links(r["url"], lang).get(norm(office)) != {dest}:
        return ""
    blocks = document(dest, lang, [])[0]
    # Both reviewed notices print the Portuguese old and new wording.
    report = (
        "廉政公署二零零零年工作報告"
        if cn
        else "Relatório das Actividades do Comissariado contra a Corrupção relativo ao ano de 2000"
    )
    contents = norm(" ".join(blocks))
    if not (norm(report) in contents and norm(report) in norm(r["summary"])):
        return ""
    if not all(
        contents.count(norm(x)) == 1
        for x in (
            "restaurante no Instituto de Formação Turística",
            "restaurante do Centro de Actividades Turísticas",
        )
    ):
        return ""
    return dest if inspect(dest, lang, r["title"], r["issue"])[1] == dest else ""


def cross_series(r, old, download=False):
    """Verify the printed series of 75/2001 without changing the catalogue field."""
    if not (
        r["id"] == "20126"
        and "2001/12/26" in r["issue"]
        and "/ii/2001/52/" in r["url"]
        and old.endswith("#75")
    ):
        return ""
    lang, title = r["lang"], r["title"]
    issue = r["url"].replace("/ii/", "/i/")
    if not file(issue).is_file():
        return ""
    # This reviewed link also occurs in the I Série issue index. Match its full
    # abstract, including the connective which only appears in the printed list.
    summary = r["summary"]
    if lang == "pt":
        summary = summary.replace(" , ", " , que ", 1)
    dest = by_abstract(issue, source(issue, lang)[0], title, summary)
    if (
        not dest
        or dest != old.replace("/ii/", "/i/")
        or not (fetch(dest) if download else file(dest).is_file())
    ):
        return ""
    if (
        inspect(dest, lang, title, r["issue"])[0] != "matched"
        or published(dest, lang) != "2001-12-26"
    ):
        return ""
    pdf = original(dict(r, source=dest, state="stored"))
    if pdf != "https://images.bo.dsaj.gov.mo/bo/i/2001/52/despsef-75-2001.pdf":
        return ""
    return dest


# The scan is shared by five extracts. Do not merge IDs or treat it as five
# individual documents. The page and location were visually checked against
# this exact file. A replacement scan needs a new review.
EXTRACTS = {
    "18463": "10/GSS/99",
    "18466": "9/GSS/99",
    "18468": "4/GSS/2000",
    "18467": "3/GSS/2000",
    "18462": "2/GSS/2000",
}
SCAN = "https://images.bo.dsaj.gov.mo/bo/ii/2000/07/extractos-7-2000.pdf"
SCAN_SHA = "dce4e73031643fe39f76360366e131d05814b405cf1c87d2305cd688d9e05401"
SCAN_PAGE = 3
PRINT_PAGE = 501


def extract_scan(r, download=False):
    code = EXTRACTS.get(r["id"])
    if not code or r["state"] == "stored" or "2000/02/16" not in r["issue"]:
        return ""
    lang = r["lang"]
    title = (
        f"第{code}號保安司司長批示"
        if lang == "cn"
        else f"Despacho do Secretário para a Segurança n.º {code}"
    )
    base, marker = urldefrag(r.get("listed_source", ""))
    if (
        norm(title) != norm(r["title"])
        or marker != "gss" + code.split("/")[0]
        or not file(base).is_file()
    ):
        return ""
    tree = html.fromstring(source(base, lang)[0])
    targets = [pdf_url(base, tag.get("src")) for tag in tree.xpath("//iframe[@src]")]
    if targets != [SCAN] or not (fetch(SCAN) if download else file(SCAN).is_file()):
        return ""
    if hashlib.sha256(file(SCAN).read_bytes()).hexdigest() != SCAN_SHA:
        raise ValueError("Review the new scan before using the extract page")
    return SCAN + f"#page={SCAN_PAGE}"


def refine(parts):
    for p in sorted(parts):
        rows = json.loads(p.read_text())
        changed = False
        for r in rows:
            old = r.get("listed_source", "")
            if r["state"] == "stored":
                if r["id"] in CASES:
                    judgment(r, True)  # The page has no original-PDF metadata.
                if dest := correction_anchor(r, r["source"]):
                    r.update(
                        listed_source=r["source"],
                        issue_problem="agency-anchor",
                        source=dest,
                        via="correction-anchor",
                    )
                else:
                    dest = follow(r["source"], r, True)
                    if not dest:
                        continue
                    r.update(refresh_url=r["source"], source=dest, via="refresh")
            elif court := judgment(r, True):
                dest = court[0]
                r.update(source=dest, state="stored", via="reviewed-judgment")
            elif not old:
                continue
            elif dest := correction(r, old):
                r.update(source=dest, state="stored", via="reviewed-notice")
            elif dest := cross_series(r, old, True):
                r.update(source=dest, state="stored", via="reviewed-series")
            else:
                extract_scan(r, True)
                continue
            print(p.name, r["id"], r["via"], dest, flush=True)
            changed = True
        if changed:
            save_rows(p, rows)


if __name__ == "__main__":
    refine(Path(".cache/resolved").glob("[cp]*[0-9]"))
