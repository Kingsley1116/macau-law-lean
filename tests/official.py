"""Recheck the reported examples against the local publications and compiled Lean."""

import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from dates import explicit
from evidence import digest, rows
from harvest import file, links, norm
from parse import document, number, numerals
from targets import inspect, published

WAGES = {"41812": "2020-11-01", "44594": "2024-01-01", "46278": "2026-01-01"}


def wage_check():
    output = subprocess.check_output([".lake/build/bin/moexport"], text=True)
    schedules = {
        fields[1]: list(map(int, fields[2:]))
        for line in output.splitlines()
        if (fields := line.split())[0] == "schedule"
    }
    dates = {
        (r["id"], r["lang"]): r["date"]
        for r in rows("results/dates.tsv.gz")
        if r["scope"] == "host" and r["id"] in WAGES
    }
    pdf = {
        (r["id"], r["lang"]): r for r in rows("results/pdf.tsv.gz") if r["id"] in WAGES
    }
    for k, date in WAGES.items():
        cn = pdf[k, "cn"]
        assert cn["sha256"] == pdf[k, "pt"]["sha256"]
        p = file(cn["url"])
        assert digest(p) == cn["sha256"]
        text = subprocess.check_output(["pdftotext", "-layout", str(p), "-"], text=True)
        left = [
            number(x)
            for x in re.findall(rf"每(?:月|週|日|小時)澳門元({numerals})元", text)
        ]
        right = [
            int(x.replace(" ", ""))
            for x in re.findall(
                r"\d\)\s+De ([\d ]+) patacas por (?:mês|semana|dia|hora)", text
            )
        ]
        expected = schedules[date.replace("-", "")[:6]]
        assert left[:4] == right[:4] == expected, (left, right, expected)
        assert left[4] == expected[3]
        assert re.search(rf"5\)\s+De {expected[3]} patacas em média por hora", text)
        for lang, pattern in [
            ("cn", r"本法律自\S+日起生效。"),
            ("pt", r"A presente lei entra em vigor no dia [^\n.]+\."),
        ]:
            clauses = re.findall(pattern, text)
            assert explicit(clauses, lang) == [(1, date)], (k, lang, clauses)
            assert dates[k, lang] == date
        print(k, date, *expected, cn["url"])


def verify_issues():
    editions = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in {"31274", "45888", "47225", "45419"}
    }
    if not json.loads(Path("results/release.json").read_text())["partial"]:
        r = editions["31274", "pt"]
        old = next(
            x
            for x in rows("results/targets.tsv.gz")
            if x["id"] == "31274" and x["lang"] == "pt"
        )
        assert old["listed_source"].endswith("#326")
        assert r["source"].endswith("#327")
        assert old["listed_source"] in links(r["issue_url"], "pt")[norm(r["title"])]
        assert inspect(old["listed_source"], "pt", r["title"]) == (
            "heading",
            r["source"],
            old["observed"],
        )
    for lang in ["cn", "pt"]:

        def read(k):
            r = editions[k, lang]
            assert digest(file(r["source"])) == r["sha256"]
            return document(r["source"], lang, [])

        blocks, _, _ = read("47225")
        assert [v for _, v in explicit(blocks, lang)] == ["2027-06-01"]
        blocks, _, _ = read("45419")
        assert {"1978-06-01", "1993-01-01"} <= {v for _, v in explicit(blocks, lang)}
        blocks, refs, _ = read("45888")
        target = "#a50" if lang == "cn" else "#a64"
        assert any(
            url.endswith(target)
            and (
                "第五十條" in blocks[i - 1] and "第六十四條" in blocks[i - 1]
                if lang == "cn"
                else "50.º" in blocks[i - 1] and "64.º" in blocks[i - 1]
            )
            for i, label, url in refs
        ), lang


def rectification_check():
    """A title is insufficient to identify a Portuguese rectification."""
    from pdf_sources import original

    full = not json.loads(Path("results/release.json").read_text())["partial"]
    catalogue = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in {"36600", "36350"}
    }
    for key, stamp, ref, page in [
        ("36600", "2015-09-07", "453/2014", "771"),
        ("36350", "2015-07-13", "117/2015", "575"),
    ]:
        cn = catalogue[key, "cn"]
        pt = catalogue[key, "pt"]
        assert published(cn["source"], "cn") == stamp
        pdf = original(cn)
        printed = subprocess.check_output(
            ["pdftotext", "-layout", str(file(pdf)), "-"], text=True
        )
        assert ref in re.sub(r"\s+", "", printed) and page in printed.splitlines()[0]
        if full:
            assert published(pt["source"], "pt") == stamp
            assert original(pt) == pdf
            blocks, _, state = document(pt["source"], "pt", [])
            assert state == "html" and ref in "".join(blocks).replace(" ", "")
    row = catalogue["36600", "pt"]
    original_link = catalogue["36350", "pt"]["source"]
    assert original_link in links(row["issue_url"], "pt")[norm(row["title"])]
    assert inspect(original_link, "pt", row["title"], row["issue"]) == (
        "wrong-date",
        "",
        "2015-07-13",
    )
    if full:
        audit = next(
            r
            for r in rows("results/targets.tsv.gz")
            if r["id"] == "36600" and r["lang"] == "pt"
        )
        assert (
            audit["issue_problem"] == "wrong-date"
            and audit["listed_source"] == original_link
        )
        assert audit["source_date"] == "2015-09-07"


def amendment_scope():
    """An amending publication can refer to articles in another document."""
    from addresses import article_index
    from parse import structure

    edition = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in {"24098", "22423"}
    }
    if ("22423", "pt") not in edition and json.loads(
        Path("results/release.json").read_text()
    )["partial"]:
        return
    addresses = list(
        r
        for r in rows("results/addresses.tsv.gz")
        if r["id"] == "24098" and r["scope"] == "self" and r["lang"] == "cn"
    )
    assert [r["target"] for r in addresses if r["resolution"] == "outside"] == [
        "2",
        "3",
        "7",
        "12",
    ]
    for lang in ["cn", "pt"]:
        a, b = edition["24098", lang], edition["22423", lang]
        amendment, links, _ = document(a["source"], lang, [])
        assert any(u.lower().endswith("despsef-55-2004" + lang) for _, _, u in links)
        assert set(article_index(structure(amendment))) == {"18", "19"}
        earlier, _, _ = document(b["source"], lang, [])
        headings = [n for k, n, _, _ in structure(earlier) if k == "A"]
        assert all(headings.count(n) == 1 for n in ["2", "3", "7", "12", "18"])


def fiscal_code():
    from parse import structure

    edition = {r["lang"]: r for r in rows("data/editions.tsv.gz") if r["id"] == "47241"}
    trees = []
    for lang, r in edition.items():
        assert r["source"].endswith("/codfiscal0001.asp")
        blocks, _, _ = document(r["source"], lang, [])
        tree = structure(blocks)
        assert [v for k, v, *_ in tree if k == "A"] == list(map(str, range(1, 313)))
        trees.append(tree)
    assert len(trees) == 2 and trees[0] == trees[1]


def navigation_and_definitions():
    from analysis import terms
    from pdf_sources import original

    ids = {"28258": 231, "28259": 232, "28261": 234, "28262": 235}
    snapshot = json.loads(Path("results/release.json").read_text())
    edition = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in ids or r["id"] == "32628"
    }
    reviewed = {
        (r["id"], r["lang"], r["kind"], r["observation"])
        for r in rows("results/review.tsv.gz")
    }
    for k, n in ids.items():
        for lang in ("cn", "pt"):
            r = edition[k, lang]
            assert r["source"].endswith("#" + str(n))
            assert digest(file(r["source"])) == r["sha256"]
            blocks, refs, _ = document(
                r["source"], lang, {str(m) for m in range(220, 246)}
            )
            label = "第六十四條" if lang == "cn" else "64.º"
            part = "#a65" if lang == "cn" else "#a64"
            assert any(label in txt and url.endswith(part) for _, txt, url in refs)
            if lang == "cn":
                assert (k, "cn", "link", "64→65") in reviewed
                if not snapshot["partial"]:
                    p = file(original(r))
                    printed = subprocess.check_output(
                        ["pdftotext", "-layout", str(p), "-"], text=True
                    )
                    assert "第六十四條" in re.sub(r"\s+", "", printed)
    for lang, expected in [
        ("cn", {"上市公司", "認可的證券交易所"}),
        ("pt", {"sociedade cotada", "bolsa de valores reconhecida"}),
    ]:
        r = edition["32628", lang]
        assert digest(file(r["source"])) == r["sha256"]
        blocks, _, _ = document(r["source"], lang, [])
        assert any({a, b} == expected for a, b, i, j in terms(blocks))


if __name__ == "__main__":
    wage_check()
    verify_issues()
    navigation_and_definitions()
    rectification_check()
    amendment_scope()
    fiscal_code()
    print("Local studies match the original Gazette sources.")
