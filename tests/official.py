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


def shared_publications():
    from pdf_sources import original
    from print_pages import PRINT_PAGES
    from readback import assets
    from shared import KEYS

    pages = {(r["id"], r["lang"]): r for r in rows("results/shared.tsv.gz")}
    assert pages.keys() == PRINT_PAGES.keys() and len(pages) == 64
    assert len({r["id"] for r in pages.values()}) == 33
    assert len({r["url"] for r in pages.values()}) == 5
    editions = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if (r["id"], r["lang"]) in KEYS
    }
    targets = {
        r["lang"]: r for r in rows("results/targets.tsv.gz") if r["id"] == "18364"
    }
    host_urls = set()
    for key, row in pages.items():
        k, lang = key
        r = editions[key]
        parent = editions[row["parent"], lang]
        assert original(parent) == row["url"] and not original(r)
        assert r["source"] == parent["source"] + "#" + row["fragment"]
        if row["parent"] == "18319":
            check = inspect(r["source"], lang, r["title"], r["issue"])
            blocks, _, mode = document(r["source"], lang, [])
            assert check[0] == "matched" and mode == "html"
            assert norm(blocks[0]) == norm(check[2])
            if k == "18364":
                assert len(blocks) == 11
                assert row["fragment"] == "A5"
                assert targets[lang]["listed_source"] == parent["source"] + "#5"
                assert targets[lang]["issue_problem"] == "heading"
                assert targets[lang]["check"] == "matched"
                assert (
                    inspect(targets[lang]["listed_source"], lang, r["title"])[1]
                    == r["source"]
                )
        if row["url"] not in host_urls:
            assert digest(file(row["url"])) == row["sha256"]
            host_urls.add(row["url"])
    assert pages["18364", "cn"]["printed_page"] == "390"
    assert pages["18364", "pt"]["printed_page"] == "391"
    assert pages["13219", "pt"]["printed_page"] == "561"
    assert pages["13216", "pt"]["printed_page"] == "567"
    assert all((k, "cn") not in pages for k in ("13219", "13216"))

    def portuguese(k):
        return document(editions[k, "pt"]["source"], "pt", {"8d", "2d"})[0]

    assert "2-D/95, de 15 de Fevereiro de 1995" in portuguese("13217")[2]
    assert "8-D194" in portuguese("13219")[1]
    assert portuguese("13216")[2].startswith("15-2-94")
    files = assets([editions["18364", "pt"]], False)["18364", "pt"]
    assert len(files) == 2 and files[-1][0].endswith(".pdf#page=41")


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


def printed_periods():
    """The label gives both bounds. The third point itself states the start."""
    examples = {
        "44335": (
            "2023-08-25",
            "2025-08-24",
            "after",
            "二零二三年八月二十五日",
            "25 de Agosto de 2023",
        ),
        "47204": (
            "2026-12-20",
            "2027-12-19",
            "before",
            "二零二六年十二月二十日",
            "20 de Dezembro de 2026",
        ),
    }
    dates = {r["id"]: r for r in rows("results/periods.tsv.gz")}
    scans = {
        r["id"]: file(r["url"])
        for r in rows("results/pdf.tsv.gz")
        if r["id"] in examples and r["lang"] == "cn"
    }
    for key, (start, finish, result, cn, pt) in examples.items():
        entry = dates[key]
        assert (entry["start"], entry["end"], entry["position"]) == (
            start,
            finish,
            result,
        )
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", "2", "-l", "2", str(scans[key]), "-"],
            text=True,
        )
        text = " ".join(text.split())
        assert "三、本批示自" + cn + "起產生效力。" in text
        assert "3. O presente despacho produz efeitos" in text and pt in text
    assert dates["46696"]["group"] == "partial"


def confirmation_check():
    """Re-read the annexes, original dates and deliberately uncorrected labels."""
    import confirmations

    saved = list(rows("results/confirmations.tsv.gz"))
    target = {r["target"]: r for r in saved}
    assert len(saved) == len(target) == 831
    assert {
        k: r["comparison"] for k, r in target.items() if r["comparison"] != "aligned"
    } == {"12301": "date", "2365": "catalogue-serial"}
    assert target["12301"]["ordinal"] == "5"
    assert target["2365"]["ordinal"] == "93"
    assert target["5770"]["ordinal"] == "374"
    assert target["5770"]["label_check"] == "placeholder"
    labels = [
        r
        for r in rows("results/status.tsv.gz")
        if confirmations.LABEL.fullmatch(r["label"])
    ]
    assert all(
        target[r["id"]]["label_check"]
        == ("placeholder" if r["id"] == "5770" else "same")
        for r in labels
    )
    raw = next(r for r in labels if r["id"] == "5770")
    assert raw["label"] == "不生效 經第xxx號法律確定不生效"
    assert (
        digest(file("https://images.bo.dsaj.gov.mo/bo/i/76/10/dl-1-76.pdf"))
        == "02e8341c9e0c223c138744911d2eb6757071239ed2cfe53bff78b56ac6b9b637"
    )
    assert "第11/2017號法律確認" in file(raw["source"]).read_text(encoding="utf8")
    for r in rows("data/editions.tsv.gz"):
        k, l = r["id"], r["lang"]
        if k in confirmations.LAWS:
            tx = document(r["source"], l, [])[0]
            tab = confirmations.table(tx, l, confirmations.LAWS[k][1])
            assert tab == [
                (s[l + "_block"], s[l + "_ref"], s[l + "_date"])
                for s in saved
                if s["law"] == k
            ]
        elif k == "12301":
            assert document(r["source"], l, [])[0][2] == (
                "一月三日" if l == "cn" else "de 3 de Janeiro"
            )
        elif k == "5770" and l == "pt":
            assert "11/2017" in document(r["source"], l, [])[0][0]
    scans = {
        r["id"]: file(r["url"])
        for r in rows("results/pdf.tsv.gz")
        if r["lang"] == "pt" and r["id"] in ("12301", "45420", "38946")
    }
    assert (
        digest(scans["12301"])
        == "771b0bb282c934159d5386a29d0b76f076a38737bb88bb5ceb6cb58838bb7ece"
    )
    assert (
        digest(scans["45420"])
        == "f4d46b8fc4caf2b29f1567d66be56c3597986a0aae8408382bfd9b49ed7a7749"
    )
    assert (
        digest(scans["38946"])
        == "39b08a56f88b2f5b1ca4e9966e59ce5d436b3ed2f50f06483fd4d75faddfde60"
    )
    for k, p, folio, cn, pt in [
        (
            "45420",
            "80",
            "567",
            "一月三日第1/94/M號法令",
            "Decreto-Lei n.º 1/94/M, de 1 de Janeiro",
        ),
        (
            "38946",
            "5",
            "1073",
            "三月八日第1/76號法令",
            "Decreto-Lei n.º 1/76, de 8 de Março",
        ),
        (
            "38946",
            "11",
            "1079",
            "八月十一日第89/84/M號法令",
            "Decreto-Lei n.º 89/84/M, de 11 de Agosto",
        ),
    ]:
        lines = subprocess.check_output(
            ["pdftotext", "-layout", "-f", p, "-l", p, str(scans[k]), "-"], text=True
        ).splitlines()
        assert folio in lines[0] and any(cn in s and pt in s for s in lines)


def reviewed_scopes():
    """Retain every raw lookup result and follow the reviewed contexts separately."""
    import csv
    from scopes import FIELDS, OUTPUT, reviewed

    with OUTPUT.open(encoding="utf8", newline="") as stream:
        report = list(csv.DictReader(stream, delimiter="\t"))
    items = [
        r
        for r in rows("results/addresses.tsv.gz")
        if r["resolution"] in ("outside", "ambiguous")
    ]
    assert [{k: r[k] for k in FIELDS[:6]} for r in report] == [
        {k: r[k] for k in FIELDS[:6]} for r in items
    ]
    checks = reviewed()
    current = {
        tuple(r[k] for k in FIELDS[:4]): r
        for r in report
        if r["relation"] not in ("multiple", "unreviewed")
    }
    assert current.keys() == checks.keys()
    assert not any(r["relation"] == "unreviewed" for r in report)
    assert all(
        r["relation"] == "multiple" and r["blocks"] == "15,54"
        for r in report
        if r["id"] == "19401"
    )
    assert any(
        r["id"] == "19401" and r["lang"] == "cn" and r["block"] == "70" for r in report
    )
    ids = {k[0] for k in checks} | {r["candidate"] for r in checks.values()} | {"19401"}
    editions = {
        (r["id"], r["lang"]): r for r in rows("data/editions.tsv.gz") if r["id"] in ids
    }
    texts = {
        key: document(r["source"], key[1], [])[0]
        for key, r in editions.items()
        if r["extraction"] == "html"
    }
    cn, pt = texts["3220", "cn"], texts["3220", "pt"]
    assert cn[13].startswith("銷五條") and "本法令第五條" in cn[30]
    assert pt[13].startswith("Art. 5.º") and "artigo 5.º" in pt[30]
    assert "Comissão de Inscrição" in pt[55] and "會計暨核數師註冊委員會" in cn[55]
    for lang in ("cn", "pt"):
        pdf = next(
            r
            for r in rows("results/pdf.tsv.gz")
            if r["id"] == "3220" and r["lang"] == lang
        )
        assert (
            pdf["sha256"]
            == digest(file(pdf["url"]))
            == "7fafd29a96dfa2cb1108cc872cd7616bed038b73b15ca2713a6f1330eee757e6"
        )
    law = texts["19401", "cn"]
    assert law[14:16] == ["第四條", "不得兼任"] and law[53:55] == [
        "第四條",
        "無投票資格",
    ]
    assert "本法律第四條" in law[69] and "無投票資格" in law[69]
    assert "1038" in texts["17210", "pt"][4775]
    assert (
        "第三十四條" in texts["6249", "cn"][183]
        and "已廢止" in texts["6249", "cn"][184]
    )
    assert texts["12622", "cn"][108].startswith("十、 —— 呼號")
    assert "75.º a 78.º e 80.º" in texts["9367", "pt"][32]
    for key, r in checks.items():
        assert r["clue"] in texts[key[:2]][int(r["context"]) - 1]
    scans = [r for r in report if r["relation"] == "volume" and r["id"] == "9367"]
    assert [(r["target"], r["page"], r["printed_page"]) for r in scans] == [
        ("75", "14", "3290"),
        ("78", "14", "3290"),
        ("80", "15", "3291"),
    ]
    volume = next(
        r
        for r in rows("results/volumes.tsv.gz")
        if r["id"] == scans[0]["candidate"] and r["lang"] == "pt"
    )
    assert volume["url"].endswith("/86/50/bo-i-50-86.pdf")
    assert (
        digest(file(volume["url"]))
        == volume["sha256"]
        == "836238f0082d02dff68918b73d8eedbf68bed8626a7d74e88c4050351efacb7a"
    )


def publication_dates():
    from parse import ORDINANCES
    from status import linked, read_status

    if json.loads(Path("results/release.json").read_text())["partial"]:
        return
    wanted = {"1908", "1665", "485", "494", "495"}
    editions = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in wanted
    }
    for key, heading, end in [
        ("1908", "Portaria n.º 22 323", "268, de 18-11-1966"),
        ("1665", "Portaria n.º 19004", "24, de 3-2-1962"),
    ]:
        row = editions[key, "pt"]
        u = row["source"]
        assert not editions[key, "cn"]["source"] and row["sha256"] == ORDINANCES[u][0]
        text = document(u, "pt", [])[0]
        assert text[0] == heading and end in text[-1]
        other = "47302" if key == "1908" else "44148"
        assert inspect(u.split("#")[0] + "#" + other, "pt", row["title"])[:2] == (
            "invalid-fragment",
            "",
        )
        assert not any("Convention (" in block for block in text)

    observations = [r for r in rows("results/targets.tsv.gz") if r["id"] == "485"]
    assert {r["lang"] for r in observations} == {"cn", "pt"}
    for r in observations:
        edition = editions["485", r["lang"]]
        assert "1935/05/15" in edition["issue"] and not edition["source"]
        assert (
            r["issue_problem"] == "wrong-date"
            and published(r["listed_source"], r["lang"])
            == r["observed"]
            == "1935-05-11"
        )
        u = linked(
            dict(
                edition,
                listed_source=r["listed_source"],
                issue_problem=r["issue_problem"],
                observed=r["observed"],
            )
        )
        assert u.endswith("/type/PTM/number/8046")
        assert read_status(file(u).read_bytes())[:2] == [
            "部令 (PTM) 8046",
            "1935-05-11",
        ]
    assert not next(r for r in rows("results/status.tsv.gz") if r["id"] == "485")[
        "source"
    ]
    assert editions["494", "pt"]["title"] == editions["495", "pt"]["title"]
    for key, n, term in [
        ("494", 68, "assistência e de salvação"),
        ("495", 62, "abalroação"),
    ]:
        assert term in document(editions[key, "pt"]["source"], "pt", [])[0][n - 1]


def historical_registration():
    from parse import structure
    from status import PT501_URL, read_status

    entries = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in {"2390", "6137", "45918"}
    }

    def body(key, lang):
        return document(entries[key, lang]["source"], lang, [])[0]

    cn, pt = body("2390", "cn"), body("2390", "pt")
    assert "第51/91/M號法令" in cn[0] and "廢止" in cn[0]
    assert "第三四條所指登記卡簽署" in cn[123] and "artigo 33.º" in pt[123]
    assert cn[191:193] == ["第三十三條", "（登記辦法）"]
    assert "報名卡應由選民簽署" in cn[194] and "assinado pelo eleitor" in pt[190]
    assert cn[198:200] == ["第三十四條", "（選民登記冊）"]
    assert pt[194:196] == ["Artigo 34.º", "(Cadernos de recenseamento)"]
    assert any(
        r["id"] == "2390"
        and r["kind"] == "paired_passage"
        and r["observation"] == "§20 · 34 / 33"
        for r in rows("results/review.tsv.gz")
    )
    pdfs = {r["lang"]: r for r in rows("results/pdf.tsv.gz") if r["id"] == "2390"}
    for lang in ("cn", "pt"):
        pdf = pdfs[lang]
        assert (
            pdf["sha256"]
            == digest(file(pdf["url"]))
            == "35d07924402e9686bb10ee040119089d6e24392457c5d7b09b1f328ca91cb40e"
        )
    glyph = body("6137", "cn")
    assert glyph[121] == "第一○條" and "第一○條" in glyph[130]
    assert any(
        t == "A" and str(x) == "10" and int(p) == 122 for t, x, _, p in structure(glyph)
    )
    if not json.loads(Path("results/release.json").read_text())["partial"]:
        label = next(r for r in rows("results/status.tsv.gz") if r["id"] == "45918")
        assert label["source"].replace("/pt-mo/", "/zh-mo/") == PT501_URL
        path = file(label["source"])
        assert digest(path) == label["sha256"]
        assert read_status(path.read_bytes()) == [
            label["title"],
            "1970-10-24",
            label["label"],
        ]
        assert b"/documents/LE0000045918/page?" in path.read_bytes()
        assert all(not entries["45918", lang]["source"] for lang in ("cn", "pt"))


def teaching_publications():
    """Inputs to the publication-order example in VersionedReference.lean."""
    from pdf_sources import original

    checks = {
        "2854": (
            "1977/06/25",
            "c5c22ea3739396ed1757179d2dd22aa237d731ab5311df6c1c30513b00b5ba11",
        ),
        "3455": (
            "1978/12/30",
            "3044fe5c911a48a74f413470390e982ef5656f3fd563652c4b3c90ff9249b0d9",
        ),
        "3688": (
            "1979/09/08",
            "4f43e8a31f0daca24b92af64ab19f987106dfaabfe4adf002f07fe9fe0911d68",
        ),
        "4499": (
            "1981/09/19",
            "e21653eb87259d21259afba057bd936e33a6f3398df7790f5372e7a1bb38a00c",
        ),
    }
    texts = {}
    for r in rows("data/editions.tsv.gz"):
        k = r["id"]
        if k not in checks or r["lang"] != "pt":
            continue
        day, seal = checks[k]
        assert day in r["issue"] and digest(file(original(r))) == seal
        texts[k] = document(r["source"], "pt", [])[0]
    current = texts["2854"]
    assert current[191].startswith("Art. 143.º") and "duas vias" in current[191]
    assert "34/81/M" in current[199] and "25/79/M" in current[173]
    assert "artigo 143.º do presente regulamento" in texts["3455"][5]
    repeal = texts["3688"][3]
    assert all(
        f in repeal
        for f in ("É revogado o n.º 2 do artigo 136.º", "22/77/M", "41/78/M")
    )
    new = texts["4499"][8]
    assert new.startswith("3.") and '"ad hoc"' in new and new in current[195]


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


def supplements():
    """The publication date and the signing date are different fields."""
    ids = {"27911": ("2009/02/19", "比較表"), "27928": ("2009/03/13", "條文編號對照表")}
    catalogue = {
        (r["id"], r["lang"]): r for r in rows("data/editions.tsv.gz") if r["id"] in ids
    }
    if (
        len(catalogue) != 4
        and json.loads(Path("results/release.json").read_text())["partial"]
    ):
        return
    targets = {
        r["id"]: r
        for r in rows("results/targets.tsv.gz")
        if r["id"] in ids and r["lang"] == "cn"
    }
    for k, (date, keyword) in ids.items():
        cn, pt = catalogue[k, "cn"], catalogue[k, "pt"]
        assert date in cn["issue"] and date in pt["issue"]
        assert targets[k]["via"] == "supplement-link"
        assert targets[k]["issue_problem"] == "wrong-date"
        assert cn["source"].endswith("/avisosoficiais_cn.asp#gce")
        assert pt["source"].endswith("/avisosoficiais.asp#gce")
        left, _, _ = document(cn["source"], "cn", [])
        right, _, _ = document(pt["source"], "pt", [])
        assert norm(left[0]) == "行政長官辦公室"
        assert right[0] == "GABINETE DO CHEFE DO EXECUTIVO"
        assert len(left) == len(right) and keyword in left[2]
        assert right[1] == "Anúncio" and "leis eleitorais" in right[2]


def homonyms():
    from pdf_sources import original

    ids = {"20659": ("01", "126/2002"), "20660": ("02", "39/2002")}
    editions = {
        (r["id"], r["lang"]): r for r in rows("data/editions.tsv.gz") if r["id"] in ids
    }
    if (
        len(editions) != 4
        and json.loads(Path("results/release.json").read_text())["partial"]
    ):
        return
    pdfs = set()
    for k, (suffix, reference) in ids.items():
        left, right = editions[k, "cn"], editions[k, "pt"]
        assert left["source"].endswith("/rectif" + suffix + "_cn.asp")
        assert right["source"].endswith("/rectif" + suffix + ".asp")
        for r in (left, right):
            body, _, _ = document(r["source"], r["lang"], [])
            assert reference in r["summary"] and reference in "".join(body).replace(
                " ", ""
            )
            assert published(r["source"], r["lang"]) == "2002-07-03"
        pdf = original(left)
        assert pdf and original(right) == pdf
        pdfs.add(pdf)
    assert len(pdfs) == 2


def air_agreement():
    """Verify the two differences in three printed language versions."""
    from pdf_sources import original
    from parse import structure

    editions = {
        r["lang"]: r for r in rows("data/editions.tsv.gz") if r["id"] == "20250"
    }
    if (
        len(editions) < 2
        and json.loads(Path("results/release.json").read_text())["partial"]
    ):
        return
    cases = [
        row
        for row in rows("results/passages.tsv.gz", False)
        if row[0] == "20250" and row[1] in ("4", "12")
    ]
    assert cases == [["20250", "4", "39:2", "39:3"], ["20250", "12", "95:4", "95:6"]]
    pdf = original(editions["cn"])
    assert pdf == original(editions["pt"]) and pdf.endswith("/avce-2-2002.pdf")
    for lang, r in editions.items():
        blocks, _, _ = document(r["source"], lang, [])
        nodes = structure(blocks)
        by_id = {n: i for i, (kind, n, _, _) in enumerate(nodes, 1) if kind == "A"}
        positions = {(parent, n): pos for kind, n, parent, pos in nodes if kind == "P"}
        assert (by_id["2"], "2") not in positions
        assert positions[by_id["3"], "2"] == 31
        assert positions[by_id["4"], "4"] == 39 and positions[by_id["12"], "3"] == 95
    pages = subprocess.check_output(
        ["pdftotext", "-layout", str(file(pdf)), "-"], text=True
    ).split("\f")
    for n, phrase in [
        (3, "本協定第二條第二款"),
        (6, "根據第四條"),
        (8, "以英文文本為準"),
        (9, "número 2 do Artigo 3.º deste Acordo"),
        (13, "nos termos do Artigo 6.º"),
        (15, "o texto inglês prevalecerá"),
        (17, "paragraph 2 of Article 3 of this Agreement"),
        (21, "pursuant to Article 6"),
        (23, "the English text shall prevail"),
    ]:
        assert phrase in " ".join(pages[n - 1].split()), (n, phrase)


def compare_prices():
    """Check the printed amounts as well as both HTML versions and the Lean input."""
    from pdf_sources import original
    from instalments import paired, summary

    data = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in ("34815", "28543", "29696", "29697")
    }
    pairs = {
        "34815": ("452", "432,233.30", "433 233,30"),
        "28543": ("1493", "1,284,400.00", "1 282 400,00"),
        "29696": ("7389", "17,000.00", "17 000,00"),
        "29697": ("7390", "184,000.00", "184 000,00"),
    }
    for k, (page, cn, pt) in pairs.items():
        left, right = data[k, "cn"], data[k, "pt"]
        pdf = original(left)
        assert pdf and pdf == original(right)
        pages = subprocess.check_output(
            ["pdftotext", "-layout", str(file(pdf)), "-"], text=True
        ).split("\f")
        raw = next(s for s in pages if s.strip() and page in s.splitlines()[0])
        assert cn in raw and pt in raw
        zh, _, _ = document(left["source"], "cn", [])
        por, _, _ = document(right["source"], "pt", [])
        assert cn in " ".join(zh)
        if k in ("29696", "29697"):
            other = pairs["29697" if k == "29696" else "29696"][2]
            assert other in " ".join(por) and pt not in " ".join(por)
        else:
            assert pt in " ".join(por)
        if k == "34815":
            receipts = paired(left["title"], zh, por)
            assert receipts[3] == [2016, 11, 43223330, 11, 43323330]
            assert summary(receipts) == [
                9,
                4008220000,
                4008220000,
                4008220000,
                4008320000,
                1,
            ]
            expected = [
                [int(x) for x in pair]
                for pair in re.findall(
                    r"⟨(\d+),(\d+)⟩",
                    Path("MacauLaw/Instalments.lean")
                    .read_text()
                    .split("def vaccines")[1]
                    .split("theorem printedComparison")[0],
                )
            ]
            assert expected == [[r[2], r[4]] for r in receipts[1:]]
            for a, b in expected:
                assert f"{a // 100:,}.{a % 100:02}" in raw
                assert f"{b // 100:,}".replace(",", " ") + f",{b % 100:02}" in raw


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


def administrative_code():
    from parse import structure

    editions = [
        r for r in rows("data/editions.tsv.gz") if r["id"] in ("18194", "18195")
    ]
    if (
        len(editions) != 4
        and json.loads(Path("results/release.json").read_text())["partial"]
    ):
        return
    assert len(editions) == 4
    assert len({r["source"] for r in editions}) == 2
    for r in editions:
        assert r["source"].endswith("/codpac" + r["lang"] + "/codpac001.asp")
        lines, _, _ = document(r["source"], r["lang"], [])
        assert [n for k, n, *_ in structure(lines) if k == "A"] == list(
            map(str, range(1, 188))
        )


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


def procedure():
    from parse import structure

    ids = {"17551", "17552"}
    papers = [r for r in rows("results/adoptions.tsv.gz") if r["id"] in ids]
    assert len(papers) == 4
    for r in papers:
        assert r["adopting_id"] == "17571" and r["url"].endswith("/dl-55-99.pdf")
        # Pages 145 and 354 were read visually in the image-only publication.
        assert (
            digest(file(r["url"]))
            == r["sha256"]
            == "ba28909816867e8c1d76643c3b3ec5250254e4c5a40ca806980b22d2707043a8"
        )
    for lang, ref, proof, debts in [
        ("cn", "第九百八十二條第二款", "證據", "債務"),
        ("pt", "n.º 2 do artigo 981.º", "provas", "dívidas"),
    ]:
        entries = [
            r
            for r in rows("data/editions.tsv.gz")
            if r["id"] in ids and r["lang"] == lang
        ]
        assert len(entries) == 2 and entries[0]["sha256"] == entries[1]["sha256"]
        text = document(entries[0]["source"], lang, [])[0]
        index = {label: pos for kind, label, _, pos in structure(text) if kind == "A"}
        assert ref in text[index["986"] + 3]
        assert proof in text[index["981"] + 2]
        assert debts in text[index["982"] + 2]
    flagged = [
        r
        for r in rows("results/review.tsv.gz")
        if r["kind"] == "paired_passage" and r["id"] in ids
    ]
    assert {r["id"] for r in flagged if r["observation"] == "§986 · 982 / 981"} == ids


def grouped_articles():
    from pdf_sources import original
    from parse import structure
    from addresses import article_index, positions

    ids = {"17210": 2116, "17234": 1271, "17551": 1314}
    sources = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in {*ids, "38949", "43791"}
    }
    for k, count in ids.items():
        labels = []
        for l in ("cn", "pt"):
            r = sources[k, l]
            data = document(r["source"], l, [])[0]
            parsed = structure(data)
            sequence = [n for t, n, *_ in parsed if t == "A"]
            assert len(sequence) == len(set(sequence)) == count
            labels.append(sequence)
            if k == "17210":
                groups = [(n, data[pos]) for t, n, _, pos in parsed if t == "R"]
                assert [n for n, _ in groups] == [
                    "1327..1329",
                    "1330..1336",
                    "1338..1372",
                ]
                assert all("14/2017" in text for _, text in groups)
                index = article_index(parsed)
                assert all(len(positions(index, str(n))) == 1 for n in range(1, 2162))
                assert "18/2022" in data[index["1337"][0]]
        assert labels[0] == labels[1]
    for k, page, refs in [
        ("38949", 35, ("1327", "1336", "1338", "1372")),
        ("43791", 18, ("1337",)),
    ]:
        pdf = file(original(sources[k, "cn"]))
        assert pdf == file(original(sources[k, "pt"]))
        text = subprocess.check_output(
            ["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
            text=True,
        )
        assert all(n + ".º" in text for n in refs)


def issue_originals():
    # The HTML boxes omit a leading zero, or use the publication year in
    # place of the year in the number. The actual issue links have both.
    ids = {
        "31642": ("desprtui-1-2012.pdf", "desprtui-01-2012.pdf", "01/GPTUI/2012"),
        "24366": ("despsef-83-2006.pdf", "despsef-83-2005.pdf", "83/2005"),
    }
    matches = {
        (r["id"], r["lang"]): r for r in rows("results/pdf.tsv.gz") if r["id"] in ids
    }
    for k, (old, new, number) in ids.items():
        for l in ("cn", "pt"):
            r = matches[k, l]
            assert r["via"] == "issue" and r["unavailable_url"].endswith("/" + old)
            assert r["url"].endswith("/" + new)
            raw = file(r["url"])
            assert digest(raw) == r["sha256"]
            printed = subprocess.check_output(
                ["pdftotext", "-layout", str(raw), "-"], text=True
            )
            assert printed.count(number) >= 2


def numbered_navigation():
    from parse import navigation_regulation, structure
    from analysis import metrics
    from pdf_sources import original

    index = {r["lang"]: r for r in rows("data/editions.tsv.gz") if r["id"] == "17332"}
    pub = original(index["cn"])
    assert pub == original(index["pt"]) and pub.endswith("/ds-115-99.pdf")
    # Visual checks of pp. 2963, 2964, 2977, 2983, 3035, 3036, 3048 and 3055.
    assert (
        digest(file(pub))
        == "4b821a8dd2ca313953a46283c4ab9cd41be679f38800fe0e5c2fb9c695b2b779"
    )
    lookups = [
        r
        for r in rows("results/addresses.tsv.gz")
        if r["id"] == "17332" and r["scope"] == "self"
    ]
    for lang, ref, inside, main, ordinal, count in [
        (
            "cn",
            "本規章第11條和附則4",
            "11. 澳門民用航空局在重新認可",
            "授予",
            "7.3（1）",
            20,
        ),
        (
            "pt",
            "número 11 do Apêndice 4.º",
            "11. Serão tidos em conta, no processo de revalidação",
            "conceder",
            "73. (1)",
            7,
        ),
    ]:
        blocks = document(index[lang]["source"], lang, [])[0]
        nodes = structure(blocks)
        assert len(nodes) == 105 and navigation_regulation(blocks) == nodes
        articles = {int(n): p for k, n, _, p in nodes if k == "A"}
        appendices = {int(n): p for k, n, _, p in nodes if k == "X"}
        assert list(articles) == list(range(1, 90))
        assert list(appendices) == list(range(1, 17))

        def unique(phrase):
            (position,) = (i for i, t in enumerate(blocks, 1) if phrase in t)
            return position

        citation = unique(ref)
        assert articles[9] < citation < articles[10]
        assert main in blocks[articles[11] - 1]
        assert appendices[4] < unique(inside) < appendices[5]
        assert blocks[articles[73] - 1].startswith(ordinal)
        entries = [r for r in lookups if r["lang"] == lang]
        assert len(entries) == count
        for r in entries:
            assert int(r["block"]) < appendices[1]
            assert int(r["blocks"]) == articles[int(r["target"])]
        assert [r["target"] for r in entries if int(r["block"]) == citation] == (
            ["11"] if lang == "cn" else []
        )
        if lang == "cn":
            # Without recognising the numbered regulation, both main and
            # appendix citations were searched in the empty host index.
            _, mentions, _, _ = metrics(blocks, lang, [], [])
            original_refs = [p for p, t, scope in mentions if scope == "self"]
            assert (
                len(original_refs) == 46
                and sum(p >= appendices[1] for p in original_refs) == 26
            )
            blocks[articles[73] - 1] += "..."
            assert not navigation_regulation(blocks)


def adjoining_numbers():
    # The first three publications are image scans examined at the pages
    # cited in REPORT. Bind the readings to those exact files.
    cases = {
        "10118": (
            "第八條第九條",
            "artigos 8.º e 9.º",
            "360d8a7f9f9d573d98e20a2ffdbaf66ea39c4f235d6ac104f241e4880f217907",
        ),
        "10849": (
            "第二十三條第二十六條",
            "15.º-A, 23.º a 26.º",
            "9e77f36203e1f427da6a08ae75f2cb3e1e8b39761f637b769af0ffe1142f933b",
        ),
        "17456": (
            "第九條第一條",
            "alínea b) do n.º 1 do artigo 9.º",
            "8b35aa4f478dbf7c1f375482f7a7571b0bfe15b8b97ee0b6bc903ef9cc2b6e28",
        ),
        "25576": (
            "第五十條第五十條",
            "artigo 50.º",
            "0a2a4d6b441affdba3894aba46c0af07d3623cc06ef0420008e9246e35b582df",
        ),
        "41847": (
            "第五十四條第四條",
            "n.º 4 do artigo 54.º",
            "d4e05a37ae529336959b5b0b7d2bc98ede9192918425048b45893e480073f30b",
        ),
    }
    # In these older translations an entire enumeration is printed without
    # separators. Each Chinese translation has its own publication and file.
    lists = {
        "5233": (
            "第四條第十條第二十四條第二十五條第三十七條第四十條第四十二條第四十四條",
            "6328af08706eafc8e3c90453134339d1bc34420fc6f1326d7ccda10e41c63fd3",
        ),
        "5622": (
            "第十二條第二十三條第三十七條第四十三條第四十四條第四十五條第五十六條第五十七條",
            "3a02c1356fd0ee9853c9110ed1ff95d33ea672602d4e90c75c57d935cedb242a",
        ),
    }
    scans = {
        (r["id"], r["lang"]): r
        for r in rows("results/pdf.tsv.gz")
        if r["id"] in cases or r["id"] in lists
    }
    editions = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if r["id"] in cases
    }
    found = {}
    for r in rows("results/review.tsv.gz"):
        if r["kind"] == "adjacent":
            assert r["lang"] == "cn" and r["id"] != "20752"
            found[r["id"], r["observation"]] = int(r["block"])
        if r["kind"] == "paired_passage" and r["id"] == "10849":
            assert not r["observation"].startswith("§35 · ")
    for k, (run, sha) in lists.items():
        assert [obs for key, obs in found if key == k] == [run]
        assert digest(file(scans[k, "cn"]["url"])) == sha
        assert scans[k, "cn"]["url"] != scans[k, "pt"]["url"]
    for k, (cn, pt, sha) in cases.items():
        first = scans[k, "cn"]
        assert first["url"] == scans[k, "pt"]["url"]
        pdf = file(first["url"])
        assert digest(pdf) == first["sha256"] == sha
        blocks = document(editions[k, "cn"]["source"], "cn", [])[0]
        assert cn in blocks[found[k, cn] - 1]
        assert pt in " ".join(document(editions[k, "pt"]["source"], "pt", [])[0])
        if k not in ("25576", "41847"):
            continue
        text = "".join(
            subprocess.check_output(
                ["pdftotext", "-raw", "-f", "1", "-l", "1", str(pdf), "-"], text=True
            ).split()
        )
        if k == "25576":
            # The same printed page includes another order using article 50.
            lead = text.split("第407/2006號行政長官批示")[1]
            assert lead.count("第五十條") == 1 and "第五十條賦予" in lead
        else:
            assert cn in text and "n.º4doartigo54.º" in text


def extract_boundaries():
    from locations import correction_anchor

    snippets = [r for r in rows("data/editions.tsv.gz") if "/extractos" in r["source"]]
    for r in snippets:
        lang = r["lang"]
        blocks, _, state = document(r["source"], lang, [])
        assert state == "html" and blocks
        if r["id"] == "20752":
            # An adjacent legislative service mentioned unrelated articles.
            assert "50/2002" in " ".join(blocks) and len(blocks) <= 12
            assert "第二十二條第八條" not in " ".join(blocks)
        if r["id"] in ("19113", "19719"):
            mark = "gce2" if r["id"] == "19113" else "gce1"
            assert r["source"].endswith("#" + mark)
            if lang == "pt" or r["id"] == "19113":
                base = r["source"].split("#")[0] + "#gce"
                assert correction_anchor(r, base) == r["source"]
                assert not correction_anchor(dict(r, summary="999/2000"), base)


def issue_counterparts():
    from counterparts import recover, listed

    added = {
        (r["id"], r["lang"]): r
        for r in rows("data/editions.tsv.gz")
        if not r["listing_id"]
    }
    assert ("20267", "cn") in added
    if (
        Path(".cache/resolved/pt395").is_file()
        and Path(".cache/resolved/cn395").is_file()
    ):
        assert ("6883", "pt") in added
    verified = {(r["id"], r["lang"]): r for r in recover(listed())}
    assert set(verified) == set(added)
    for k, entry in added.items():
        assert verified[k]["source"] == entry["source"]
        assert entry["extraction"] == "html"


def reprint_and_order():
    from legacy import linked_pdf

    def selected(name):
        return {
            (r["id"], r["lang"]): r
            for r in rows(name)
            if r["id"] in {"10253", "28713", "39876"}
        }

    editions = selected("data/editions.tsv.gz")
    scans = selected("results/pdf.tsv.gz")
    issues = selected("results/volumes.tsv.gz")
    checks = selected("results/targets.tsv.gz")
    # First pages of the two supplements, read directly from the scans.
    for lang in ("pt", "cn"):
        initial = editions["28713", lang]
        later = editions["10253", lang]
        assert "13-A/90" in initial["title"] and "1990/05/15" in initial["issue"]
        assert not initial["source"] and ("28713", lang) not in scans
        assert checks["28713", lang]["listed_source"] == later["source"]
        assert checks["28713", lang]["issue_problem"] == "wrong-date"
        assert published(later["source"], lang) == "1991-03-12"
        issue = issues["28713", lang]
        assert issue["scope"] == "issue"
        assert (
            digest(file(issue["url"]))
            == "a5e11d33fc02ab158f813cd299f784a5dac0bbc3eabbf034fafbcb1052f1237b"
        )
        assert (
            digest(file(scans["10253", lang]["url"]))
            == "95f32c280dd0329f4c6345954da039517f357976c3a039e59742fec7ae77ead8"
        )
        # Despacho n.º 202/GM/89 is printed on p. 7599 of the 4th supplement.
        order = editions["39876", lang]
        assert (
            linked_pdf(dict(order, url=order["issue_url"]))
            == order["source"]
            == scans["39876", lang]["url"]
        )
        assert (
            digest(file(order["source"]))
            == "cb4bad7a0c16ab18098db2a10c43b19fa471e711589acb0de15bdd39210cbb7f"
        )


def historical_scans():
    """Verify source-specific decisions and both locators of each sample."""
    from scan_checks import checks, starts, key, ACCEPTED, secondary
    from pdf_sources import alternative, original
    from legacy import linked_pdf

    reviewed = checks()
    decisions = set()
    for (fields, url), row in reviewed.items():
        assert digest(file(url)) == row["sha256"]
        lang, issue_url, issue, title = fields
        assert linked_pdf(dict(lang=lang, url=issue_url, title=title)) == url
    all_links = {r["url"] for r in reviewed.values()}
    targets = {
        (r["id"], r["lang"]): r
        for r in rows("results/targets.tsv.gz")
        if r["via"] == "scan-review"
    }
    rejected = set()
    checks_88 = {}
    secondary_ids = set()
    headings = {k[0] for k in reviewed}
    for r in rows("data/editions.tsv.gz"):
        ident = r["id"], r["lang"]
        if r["id"].isdigit() and key(r) in headings:
            doc = dict(r, url=r["issue_url"])
            candidate = alternative(doc, original(doc))
            if review := secondary(doc, candidate):
                assert review["scan"] in {"partial", "serial", "mismatch"}
                assert r["extraction"] == "html" and r["state"] == "stored"
                assert r["sha256"] == digest(file(r["source"]))
                decisions.add((key(r), candidate))
                secondary_ids.add(ident)
                continue
        if r["source"] not in all_links and ident not in targets:
            continue
        url = r["source"] or targets[ident]["listed_source"]
        record = key(r), url
        if record not in reviewed:
            continue
        decisions.add(record)
        entry = reviewed[record]
        if entry["decision"] in ACCEPTED:
            assert r["state"] == "stored" and r["sha256"] == entry["sha256"]
            if "110/GM/88" in r["title"]:
                assert r["id"] == "print-4d2d05576f184efc"
                checks_88[r["lang"]] = (
                    url.split("/")[-1],
                    entry["page"],
                    entry["printed_page"],
                )
        else:
            assert r["state"] == "unlinked" and not r["source"]
            assert targets[ident]["listed_sha256"] == entry["sha256"]
            assert targets[ident]["observed"] == entry["heading"]
            rejected.add(ident)
    assert decisions == set(reviewed)
    assert rejected == set(targets)
    assert not any(
        (r["id"], r["lang"]) in rejected | secondary_ids
        for r in rows("results/pdf.tsv.gz")
    )
    assert secondary_ids == {
        ("12715", "cn"),
        ("12715", "pt"),
        ("9796", "cn"),
        ("9796", "pt"),
        ("10643", "cn"),
        ("10643", "pt"),
        ("3574", "pt"),
        ("8523", "pt"),
        ("8799", "pt"),
    }
    assert checks_88 == {
        "cn": ("pt-126-88-cn.pdf", "3", "4208"),
        "pt": ("ds-110-88.pdf", "1", "4208"),
    }
    confirmed = set()
    for r in rows("results/volumes.tsv.gz"):
        if r["scope"] != "issue" or not r["page"]:
            continue
        doc = r["id"]
        if doc.isdigit():
            assert (doc, r["lang"]) in secondary_ids
            doc += ":" + r["lang"]
        k = doc, r["url"], r["sha256"]
        point = starts()[k]
        assert r["sha256"] == digest(file(r["url"]))
        assert (int(r["page"]), r["printed_page"]) == (point["page"], point["printed"])
        confirmed.add((k, r["lang"]))
    assert confirmed == {
        (k, l)
        for k in starts()
        for l in ("cn", "pt")
        if ":" not in k[0] or k[0].endswith(":" + l)
    }
    originals = {
        (
            "10402",
            "pt",
        ): "d78a5023ff8ec225526e1fe463c97eed9b078086c95e17739bef86d3d4a5ddd7",
        (
            "10409",
            "pt",
        ): "d46dbf614910b2ebda7cdf41ec81c8d566ca1b1705018dda1b132646995b8866",
        (
            "13070",
            "cn",
        ): "10850068343f4bcd1282295d26806351d6f3789e06d7aa18b1adf50d7cab8924",
        (
            "13070",
            "pt",
        ): "a5f85612e0f61203cc2eda2d5f461b671c72005c6471858dbb679e3fa2d92578",
    }
    for r in rows("results/pdf.tsv.gz"):
        ident = (r["id"], r["lang"])
        if ident in originals:
            assert r["sha256"] == originals.pop(ident) == digest(file(r["url"]))
    assert not originals
    for r in rows("data/editions.tsv.gz"):
        if r["id"] == "10652":
            assert "55/78" in r["summary"]
        if r["id"] == "3574" and r["lang"] == "pt":
            assert document(r["source"], "pt", [])[0][0] == "Decreto n.º 58/78"


def historical_pages():
    from judgments import CASES, reviewed
    from locations import follow

    ids = set(CASES) | {"14122", "14668", "15967", "16165", "17210", "17257"}
    entries = {
        (r["id"], r["lang"]): r for r in rows("data/editions.tsv.gz") if r["id"] in ids
    }
    checks = {
        (r["id"], r["lang"]): r
        for r in rows("results/targets.tsv.gz")
        if r["id"] in ids
    }
    scans = {
        (r["id"], r["lang"]): r for r in rows("results/pdf.tsv.gz") if r["id"] in ids
    }
    for lang in ("cn", "pt"):
        assert entries["15967", lang]["extraction"] == (
            "no-version" if lang == "cn" else "html"
        )
        if lang == "cn":
            row = entries["15967", lang]
            assert follow(checks["15967", lang]["refresh_url"], row) == row["source"]
            assert document(row["source"], lang, []) == ([], [], "no-version")
        assert entries["14122", lang]["extraction"] == "pdf-notice"
        assert entries["14668", lang]["extraction"] == (
            "no-version" if lang == "cn" else "html"
        )
        assert checks["17210", lang]["check"] == "approval-date"
        assert (
            checks["17210", lang]["source_date"]
            == checks["17257", lang]["source_date"]
            == "1999-08-03"
        )
        assert "1999/08/02" in entries["17210", lang]["issue"]
        r = entries["16165", lang]
        assert (
            follow(checks["16165", lang]["refresh_url"], dict(r, url=r["issue_url"]))
            == r["source"]
        )
        assert r["source"].endswith("#ss2") and r["extraction"] == "html"
        for k in CASES:
            r = entries[k, lang]
            scan = scans[k, lang]
            assert r["extraction"] == ("empty" if lang == "cn" else "html")
            assert reviewed(dict(r, url=r["issue_url"])) == (r["source"], scan["url"])
            assert scan["sha256"] == CASES[k][-1] == digest(file(scan["url"]))
    # These two rectifications linked in the code name other provisions.
    for path, needle in (
        ("04/rectif01.asp", "652.º-C"),
        ("23/rectif02_cn.asp", "第五百八十三條"),
    ):
        lang = "cn" if "_cn" in path else "pt"
        words = " ".join(
            document("https://bo.dsaj.gov.mo/bo/i/2000/" + path, lang, [])[0]
        )
        assert needle in words and "986" not in words and "九百八十六" not in words


def locations_check():
    from locations import (
        EXTRACTS,
        SCAN_SHA,
        cross_series,
        correction,
        extract_scan,
        follow,
    )
    from pdf_sources import original

    ids = set(EXTRACTS) | {
        "20126",
        "20405",
        "18354",
        "45749",
        "19055",
        "19056",
        "18631",
    }
    targets = {
        (r["id"], r["lang"]): r
        for r in rows("results/targets.tsv.gz")
        if r["id"] in ids
    }
    assert len(targets) == len(ids) * 2
    for r in rows("data/editions.tsv.gz"):
        k, l = r["id"], r["lang"]
        if k not in ids:
            continue
        audit = targets[k, l]
        old = audit["listed_source"]
        r["url"] = r["issue_url"]
        if k in EXTRACTS:
            loc = extract_scan(dict(r, listed_source=old))
            assert loc.endswith("#page=3") and digest(file(loc)) == SCAN_SHA
            assert r["state"] != "stored"
        elif k == "20126":
            assert cross_series(r, old) == r["source"] and old.endswith("#75")
            scan = file(original(r))
            printed = subprocess.check_output(
                ["pdftotext", "-layout", str(scan), "-"], text=True
            )
            assert all(x in printed for x in ("2364", "第一組", "2001", "75/2001"))
        elif k == "20405":
            assert (
                correction(r, old) == r["source"] and audit["via"] == "reviewed-notice"
            )
        elif k in ("18354", "45749"):
            assert follow(audit["refresh_url"], r) == r["source"]
            assert r["extraction"] == "html"
        elif k in ("19055", "19056"):
            assert inspect(old, l, r["title"], r["issue"])[1] == r["source"]
            blocks = document(r["source"], l, [])[0]
            assert len(blocks) == (26 if k == "19055" else 8) and norm(
                blocks[0]
            ) == norm(r["title"])
        else:
            assert published(r["source"], l) == "2000-05-08"
            assert original(r).endswith("/despsasc-24-2000.pdf")


if __name__ == "__main__":
    grouped_articles()
    procedure()
    reprint_and_order()
    historical_pages()
    historical_scans()
    numbered_navigation()
    adjoining_numbers()
    extract_boundaries()
    issue_counterparts()
    locations_check()
    issue_originals()
    wage_check()
    verify_issues()
    shared_publications()
    navigation_and_definitions()
    rectification_check()
    amendment_scope()
    publication_dates()
    historical_registration()
    teaching_publications()
    reviewed_scopes()
    confirmation_check()
    printed_periods()
    supplements()
    homonyms()
    air_agreement()
    compare_prices()
    fiscal_code()
    administrative_code()
    print("Local studies match the original Gazette sources.")
