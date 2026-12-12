import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import roundtrip
from analysis import compare, metrics, refs, terms
from catalogue import entries, page
from harvest import decode, key, norm, safe
from parse import document, extract_section, heading, number, quotations, structure
from rules import rules


class Data(unittest.TestCase):
    def test_encodings(self):
        for lang, source, enc in [
            ("cn", "澳門基本法", "big5"),
            ("pt", "Região · Artigo 1.º", "cp1252"),
        ]:
            self.assertEqual(decode(source.encode(enc), lang), source)
        self.assertEqual(
            decode(b"charset=utf-8 " + "澳門".encode(), "cn"), "charset=utf-8 澳門"
        )

    def test_listing(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "cn1"
            raw = """找到1項結果<Text>-</Text>瀏覽: 1<Text>/</Text>1
              <td class="col-md-9"><a href="/cn/bo/a/link/123">第1號法律</a>, 摘要</td>
              <td class="r"><a href='https://bo.dsaj.gov.mo/bo/i/'>第1期</a></td>"""
            p.write_text(raw)
            r = list(entries(p))[0]
            self.assertEqual((r["id"], r["title"]), ("123", "第1號法律"))
            p.write_text(raw.replace("找到1", "找到2"))
            with self.assertRaises(ValueError):
                page(p)
            p.write_text("<html>Unavailable</html>")
            with self.assertRaises(ValueError):
                page(p)

    def test_integrity(self):
        self.assertTrue(safe("https://bo.dsaj.gov.mo/bo/i/test.asp"))
        self.assertFalse(safe("https://bo.dsaj.gov.mo.example.com/bo/test"))
        self.assertFalse(safe("file:///bo/other"))
        self.assertEqual(
            key("https://bo.dsaj.gov.mo/bo/x#1"), key("https://bo.dsaj.gov.mo/bo/x#2")
        )
        self.assertEqual(norm("Portaria n.º 2/2022"), norm("PORTARIA N.o 2 / 2022"))

        self.assertEqual(norm("Despacho n.° 399/2009"), norm("Despacho n.º 399/2009"))

    def test_circle_in_historic_serials(self):
        from parse import article_digits

        for label in ("第一○條", "第一Ｏ條", "第一O條", "第一〇條"):
            self.assertEqual(heading(label), ("A", "10"))
            self.assertEqual(heading(label + "——適用。"), ("A", "10"))
            self.assertEqual(
                [n for _, n in refs("適用" + label + "第二款。", "cn")], ["10"]
            )
            blocks = [label + "——適用。", "依本法令" + label + "辦理。"]
            _, mentions, _, issues = metrics(blocks, "cn", structure(blocks), [])
            self.assertEqual(mentions, [(2, "10", "self")])
            self.assertFalse([i for i in issues if i[0] == "absent"])
            self.assertEqual(blocks[0], label + "——適用。")
            old = [
                "第一條",
                "依本法令" + label + "辦理。",
                label + "及第一一條",
                "* 已廢止",
            ]
            nodes = structure(old)
            self.assertIn(("R", "10..11", 0, 3), nodes)
            _, _, _, issues = metrics(old, "cn", nodes, [])
            self.assertIn(("inactive", 2, "10"), issues)
            self.assertNotIn(("absent", 2, "10"), issues)
        self.assertEqual(heading("第三Ｏ八條"), ("A", "308"))
        for s in [
            "第○條",
            "第OO條",
            "第八十O條",
            "第八-O條",
            "第三O款",
            "第1O條",
            "銷五條",
            "一○元",
        ]:
            self.assertEqual(article_digits(s), s)
        self.assertEqual(heading("第八-O條"), ("A", "8-O"))

    def test_headings(self):
        self.assertEqual(number("一百零二"), 102)
        self.assertEqual(number("十五萬"), 150000)
        self.assertEqual(number("二零二六"), 2026)
        for a, b in [
            ("第一卷", "LIVRO I"),
            ("第三編", "TÍTULO III"),
            ("第九章", "CAPÍTULO IX"),
            ("第二分節", "SUBSECÇÃO II"),
            ("第一百四十五條", "Artigo 145.º"),
            ("附件二", "Anexo II"),
            ("第一節", "SECÇÃO I"),
            ("第三條-A", "Artigo 3.º-A"),
            ("第十五條A", "Artigo 15.º-A"),
            ("\x04第八百五十一條", "Artigo 851.º"),
            ("第九百三十條*，**", "Artigo 930.º*, **"),
            ("第六百五十二條 - A*", "Artigo 652.º- A*"),
            ("第六百五十二條 - B*", "Artigo 652.º - B*"),
            ("第六百五十二條 - C*", "Artigo 652.º-C*, **"),
            ("第三百二十三 - A條*", "Artigo 323.º-A*"),
            ("第二十八-A條", "Artigo 28-A.º"),
        ]:
            self.assertIsNotNone(heading(a))
            self.assertEqual(heading(a), heading(b))
        self.assertIsNone(heading("本法律第三條"))
        self.assertIsNone(heading("artigo 1.º da lei"))
        self.assertEqual(
            heading("Artigo 10.º Quando o Hino Nacional é executado"), ("A", "10")
        )
        self.assertEqual([v for _, v in refs("本法律第三十六-B條", "cn")], ["36-B"])
        self.assertEqual(
            [v for _, v in refs("artigo 36-B.º da presente lei", "pt")], ["36-B"]
        )

    def test_spaced_letter_kept_before_markers(self):
        for lang, head in (
            ("cn", "第六百五十二條 - C*"),
            ("pt", "Artigo 652.º-C*, **"),
        ):
            self.assertEqual(heading(head), ("A", "652-C"))
            self.assertEqual(metrics([head], lang, structure([head]), [])[1], [])

    def test_repeal_group_is_one_source_position(self):
        from addresses import article_index, positions

        for lang, blocks in [
            (
                "cn",
                [
                    "第一條",
                    "根據本法律第三條",
                    "第二條至第四條*",
                    "* 已廢止 - 請查閱：第3/2024號法律",
                    "第五條",
                ],
            ),
            (
                "pt",
                [
                    "Artigo 1.º",
                    "Segundo o artigo 3.º da presente lei",
                    "Artigo 2.º a Artigo 4.º*",
                    "* Revogado - Consulte também: Lei n.º 3/2024",
                    "Artigo 5.º",
                ],
            ),
        ]:
            nodes = structure(blocks)
            self.assertEqual(
                nodes, [("A", "1", 0, 1), ("R", "2..4", 0, 3), ("A", "5", 0, 5)]
            )
            ix = article_index(nodes)
            for n in ("2", "3", "4"):
                self.assertEqual(positions(ix, n), [3])
            self.assertEqual(positions(ix, "3-A"), [])
            _, mentions, _, issues = metrics(blocks, lang, nodes, [])
            self.assertEqual(mentions, [(2, "3", "self")])
            self.assertIn(("inactive", 2, "3"), issues)
            self.assertFalse(any(t in ("gap", "absent") for t, *_ in issues))
            self.assertNotIn(
                "R", [n[0] for n in structure(blocks[:3] + ["* In force"])]
            )
        self.assertFalse(structure(["第五條至第二條*", "* 已廢止"]))

    def test_historical_heading_and_footnote_forms(self):
        for lang, head in [
            ("cn", "第五條(*)"),
            ("cn", "第五條（*）"),
            ("cn", "第五條（購買書籍和學習用具的津貼）"),
            ("pt", "Art. 5.º *"),
            ("pt", "Art. 5.º - 1. O curso"),
            ("cn", "第五條——一、課程"),
        ]:
            self.assertEqual(heading(head), ("A", "5"))
            self.assertFalse(metrics([head], lang, structure([head]), [])[1])
        for text in ("第五條（a）項所指", "Art. 5.º do tratado", "第三條的一部分"):
            self.assertIsNone(heading(text))
        blocks = ["第七條——不影響本法第五條。", "根本法第二十條"]
        self.assertEqual(
            metrics(blocks, "cn", structure(blocks), [])[1],
            [(1, "5", "self"), (2, "20", "mention")],
        )

    def test_two_consecutive_repeal_numbers(self):
        for text, note, skip in [
            ("第六條及第七條*", "* 已廢止", "第六條及第九條*"),
            ("Artigo 6.º e Artigo 7.º", "* Revogado", "Artigo 6.º e Artigo 9.º"),
        ]:
            self.assertEqual(structure([text, note]), [("R", "6..7", 0, 1)])
            self.assertFalse(structure([skip, note]))
            self.assertFalse(structure([text, "* Alterado"]))

    def test_inline_articles_and_quoted_scope(self):
        blocks = [
            "第一條 標題",
            "第二條 在本法第一條所述情況",
            "文中引述“本法第三條的規定”",
        ]
        nodes = structure(blocks)
        self.assertEqual(nodes, [("A", "1", 0, 1), ("A", "2", 0, 2)])
        targets, mentions, _, issues = metrics(blocks, "cn", nodes, [])
        self.assertEqual(targets["self"], ["1"])
        self.assertEqual(mentions, [(2, "1", "self"), (3, "3", "quoted")])
        self.assertFalse(issues)
        self.assertFalse(heading("第三條的規定"))
        text = ["«Artigo 1.º da presente lei» e artigo 2.º da presente lei."]
        self.assertEqual(metrics(text, "pt", [], [])[0]["self"], ["2"])

    def test_hierarchy(self):
        a = structure(
            [
                "第一章",
                "第一節",
                "第一條",
                "一、試驗",
                "（一）款",
                "第二條",
                "（一）直接",
                "附件一",
                "第一條",
            ]
        )
        self.assertEqual([p for k, n, p, i in a], [0, 1, 2, 3, 4, 2, 6, 0, 8])
        self.assertEqual(
            structure(["Artigo 1.º", "1. Teste", "a) Sim", "b) Não"])[-1],
            ("I", "b", 2, 4),
        )

    def test_numbered_regulation_requires_context_and_complete_sequences(self):
        from parse import NAVIGATION_PT, navigation_regulation

        body = [f"{i}. Texto" for i in range(1, 90)]
        body[8] = "9. No número 11 do Apêndice 4.º e no número 59 deste Regulamento."
        appendix = [f"APÊNDICE {i}.º" for i in range(1, 17)]
        prefix = ["Nota", *NAVIGATION_PT, "PARTE I"]
        blocks = prefix + body + ["APÊNDICES", *appendix]
        nodes = structure(blocks)
        self.assertEqual(
            [x[:2] for x in nodes],
            [("A", str(i)) for i in range(1, 90)]
            + [("X", str(i)) for i in range(1, 17)],
        )
        self.assertEqual(metrics(blocks, "pt", nodes, [])[1], [(13, "59", "self")])
        for invalid in (
            blocks[:-1],
            blocks[1:],
            blocks[:33] + blocks[34:],
            blocks[:80] + ["1. A"] + blocks[80:],
        ):
            self.assertFalse(navigation_regulation(invalid))
        self.assertFalse(metrics([body[8]], "pt", [], [])[1])

    def test_code_hierarchy(self):
        zh = [
            "第一卷",
            "第二編",
            "第三章",
            "第一節",
            "第二分節",
            "第四條",
            "第五條",
            "第二節",
        ]
        pt = [
            "LIVRO I",
            "TÍTULO II",
            "CAPÍTULO III",
            "SECÇÃO I",
            "SUBSECÇÃO II",
            "Artigo 4.º",
            "Artigo 5.º",
            "SECÇÃO II",
        ]
        self.assertEqual(structure(zh), structure(pt))
        self.assertEqual([n[2] for n in structure(zh)], [0, 1, 2, 3, 4, 5, 5, 3])

    def test_quotes(self):
        blocks = [
            "第四十六條",
            "“第一百二十四條",
            "一、條文",
            "第一百三十條",
            "本法律第一百一十七條。”",
            "第四十七條",
        ]
        self.assertEqual(list(quotations(blocks)), [2, 3, 4, 5])
        nodes = structure(blocks)
        self.assertEqual(len(nodes), 2)
        _, refs0, _, issues = metrics(blocks, "cn", nodes, [])
        self.assertIn((5, "117", "quoted"), refs0)
        self.assertFalse(issues)

    def test_nested_amendment_quotes(self):
        for embedded in [
            ["“第三條", "一、文中“用語”指甲。", "第四條", "二、文字。”"],
            ["«Artigo 3.º", "1. O termo «obra» abrange", "Artigo 4.º", "Fim.»"],
        ]:
            blocks = ["第一條", *embedded, "第二條"]
            self.assertEqual(list(quotations(blocks)), [2, 3, 4, 5])
            self.assertEqual([n[1] for n in structure(blocks)], ["1", "2"])

    def test_shared_metadata_sections(self):
        def box(name):
            return (
                '<table class="fichacn"><tr><td>公報編號'
                '<table class="fichatopcn"><tr><td>'
                f'<a name="{name}"></a>頁數</td></tr></table></td></tr></table>'
            )

        first = box("1") + '<h2>批示一</h2><a name="inside"></a><p>第一條</p>'
        s = "開頭" + first + box("2") + "<h2>批示二</h2>"
        anchors = {
            name: [s.index(f'<a name="{name}"')] for name in ["1", "inside", "2"]
        }
        self.assertEqual(extract_section(s, anchors, "1", []), (first, ""))
        with patch("parse.source", return_value=(s, anchors)):
            blocks, links, state = document(
                "https://bo.dsaj.gov.mo/bo/example.asp#1", "cn", ["1"]
            )
            self.assertEqual((blocks, links, state), (["批示一", "第一條"], [], "html"))
        self.assertEqual(
            extract_section(s, {"1": [2, 4]}, "1", []), ("", "anchor-duplicate")
        )
        self.assertEqual(extract_section(s, anchors, "3", []), ("", "anchor-missing"))

    def test_explicit_language_placeholder_is_not_a_chinese_edition(self):
        cn = "<h2>第287/96/M號訓令</h2><h3>十一月十一日</h3><b>沒有中文版</b><h1>[ 葡文版本 ]</h1>"
        for extra, state in [("", "no-version"), ("<p>第一條</p>", "html")]:
            with patch("parse.source", return_value=(cn + extra, {})):
                self.assertEqual(
                    document("https://bo.dsaj.gov.mo/bo/page.asp", "cn", [])[2], state
                )

    def test_pdf_viewer_is_not_parallel_text(self):
        for lang, label in [("cn", "PDF文本"), ("pt", "Disponível em formato PDF")]:
            cover = f'<h2>Test</h2><h3>1996</h3><p><i>{label}</i></p><iframe src="doc.pdf"></iframe>'
            for extra in ("", '<p><a href="annex.pdf">Annex</a></p>'):
                with patch("parse.source", return_value=(cover + extra, {})):
                    self.assertEqual(
                        document("https://bo.dsaj.gov.mo/bo/page.asp", lang, []),
                        ([], [], "pdf-notice"),
                    )
            for real in (
                cover + "<p>Artigo único</p>",
                "<p>生效</p>" + cover,
                cover.replace("doc.pdf", "page.asp"),
            ):
                with patch("parse.source", return_value=(real, {})):
                    self.assertEqual(
                        document("https://bo.dsaj.gov.mo/bo/page.asp", lang, [])[2],
                        "html",
                    )

    def test_one_finding_per_contiguous_list(self):
        run = "第四條第十條第二十四條第二十五條"
        self.assertEqual(
            metrics([run + "及第三條"], "cn", [], [])[3], [("adjacent", 1, run)]
        )

    def test_older_letters_and_adjacent_numbers(self):
        blocks = [
            "第十五條A、第二十三條第二十六條",
            "第五十條第五十條",
            "第五十四條第四款",
        ]
        _, mentions, _, issues = metrics(blocks, "cn", [], [])
        self.assertEqual(
            [m[1] for m in mentions], ["15-A", "23", "26", "50", "50", "54"]
        )
        self.assertEqual(
            issues,
            [
                ("adjacent", 1, "第二十三條第二十六條"),
                ("adjacent", 2, "第五十條第五十條"),
            ],
        )
        for text in (
            "第三條B，D及E款",
            "第三條C及D項",
            "第三條F）項",
            "第三條A至F項",
            "第三條a項",
        ):
            self.assertEqual([n for _, n in refs(text, "cn")], ["3"])
        for text in ("第三條A及四月二十日", "第三條A，條文如下", "第三條A，第三條B"):
            self.assertEqual([n for _, n in refs(text, "cn")][0], "3-A")

    def test_inline_extract_has_its_own_context_and_stop(self):
        raw = (
            '<h3><a name="a">Section</a></h3><p>Lead</p>'
            '<p>Por <a name="a1">despacho</a> um.</p><p>Details</p>'
            '<p><a name="a2">Outro</a></p>'
            '<h3><a name="b">Next office</a></h3><p>Other record</p>'
        )
        anchors = {k: [raw.index(f'<a name="{k}"')] for k in ("a", "a1", "a2", "b")}
        base = "https://bo.dsaj.gov.mo/bo/ii/2002/32/extractos.asp#"
        with patch("parse.source", return_value=(raw, anchors)):
            self.assertEqual(
                document(base + "a1", "pt", [])[0], ["Por despacho um.", "Details"]
            )
            self.assertEqual(document(base + "a", "pt", [])[0], ["Section", "Lead"])
            self.assertEqual(document(base + "a2", "pt", [])[0], ["Outro"])

    def test_links(self):
        lines = ["第一條", "本法律第二條。", "第四條"]
        edges = [
            (
                1,
                "第七十一條",
                "https://bo.dsaj.gov.mo/bo/i/1999/leibasica/index_cn.asp#a72",
            )
        ]
        ts, _, _, issues = metrics(lines, "cn", structure(lines), edges)
        self.assertIn(("absent", 2, "2"), issues)
        self.assertIn(("gap", 0, "1…4"), issues)
        self.assertIn(("link", 1, "71→72"), issues)
        self.assertEqual(ts["basic"], ["72"])
        self.assertEqual(
            [v for _, v in refs("artigos 98.º e 99.º", "pt")], ["98", "99"]
        )
        self.assertEqual(
            sorted(v for _, v in refs("第九十八條和九十九條", "cn")), ["98", "99"]
        )

    def test_invalid_diploma_links_do_not_become_targets(self):
        prefix = "https://bo.dsaj.gov.mo/isapi/go.asp?d="
        suffixes = [
            'dl-66-94cn"',
            "dl-66-94,dl-67-94",
            "",
            "-",
            "/isapi/go.asp?d=dl-66-94cn",
            "dl-66-94cn#article",
        ]
        targets, _, explicit, _ = metrics(
            ["第一條"], "cn", [], [(1, "第66/94/M號法令", prefix + s) for s in suffixes]
        )
        self.assertEqual(explicit, [(1, "D", "dl-66-94")])
        self.assertEqual(targets["diploma"], ["dl-66-94"])

    def test_equivalent_printed_references(self):
        for cn, pt, wanted in [
            ("第四-A條", "o artigo 4.º – A,", ["4-A"]),
            ("第四 - A條", "o artigo 4.º- A do Código", ["4-A"]),
            ("第六百五十二條 - D", "o artigo 652.º - D.", ["652-D"]),
            (
                "第二十一至第二十三條及第三條",
                "artigos 21.º a 23.º e o artigo 3 da Tabela",
                ["21", "23", "3"],
            ),
            ("第五和第六條", "Artigos 5.º e 6.º", ["5", "6"]),
            ("第二條", "Artigo 2.º - A lei", ["2"]),
        ]:
            self.assertEqual([v for _, v in refs(cn, "cn")], wanted)
            self.assertEqual([v for _, v in refs(pt, "pt")], wanted)

    def test_schedule_counts_centavos_and_repeated_years(self):
        from instalments import paired, summary, observation

        title = "第200/2014號行政長官批示"
        cn = [
            "金額為$1,000.10（澳門幣），分段支付如下：",
            "甲",
            "2014年",
            "$1.01",
            "乙",
            "2014年",
            "$999.09",
        ]
        pt = [
            "pelo montante de $ 1 000,10 (patacas), com escalonamento",
            "A",
            "Ano 2014",
            "$ 1,01",
            "B",
            "Ano 2014",
            "$ 999,09",
        ]
        schedule = paired(title, cn, pt)
        self.assertEqual(summary(schedule), [2, 100010, 100010, 100010, 100010, 0])
        self.assertFalse(observation(summary(schedule)))
        self.assertEqual(
            summary(paired(title, cn, pt[:-1] + ["$ 999,99"]))[4:], [100100, 1]
        )
        for changed in (
            pt[:-1] + ["$ 999,09 / $ 0,00"],
            pt[:-2] + ["Ano 2015", "$ 999,09"],
            pt + ["Ano 2017"],
            pt[:-1] + ["$ 9,09,09"],
            pt[1:],
        ):
            self.assertFalse(paired(title, cn, changed))
        self.assertFalse(paired("第1/2010號法律", cn, pt))
        self.assertFalse(
            paired(title, cn, [pt[0].replace("patacas", "dólares"), *pt[1:]])
        )
        self.assertEqual(
            summary([[0, 1, 5, 1, 5], [2020, 3, 2, 3, 3], [2021, 5, 3, 5, 2]])[-1], 2
        )

    def test_tariff_headings_are_not_references(self):
        for cn, pt in [
            ("第十九條：表演", "Artigo19.º — Espectáculos"),
            ("第十六——A條：戀愛‧電影館*", "Artigo 16.º - A — Cinemateca • Paixão*"),
        ]:
            self.assertIsNotNone(heading(cn))
            self.assertEqual(heading(cn), heading(pt))
        for texts in [
            ["第一條", "———", "《收費表》", "第一章：文化中心", "第一條：租金"],
            [
                "Artigo 1.º",
                "———",
                "Tabela de Preços",
                "CAPÍTULO I — Centro Cultural",
                "Artigo 1.º — Rendas",
            ],
        ]:
            nodes = structure(texts)
            self.assertEqual([k for k, *_ in nodes], ["A", "X", "C", "A"])
            self.assertEqual(nodes[-1][2], 3)
        self.assertFalse(heading("Tabela de Preços"))

    def test_comparing_printed_article_numbers(self):
        from passages import align, comparable, substitution

        cn = align(
            {"2": [1], "3": [4]},
            [
                (1, "2", "mention"),
                (2, "1", "mention"),
                (2, "1", "mention"),
                (3, "4", "quoted"),
                (5, "2", "self"),
            ],
        )
        pt = align(
            {"2": [1], "3": [5]},
            [
                (2, "1", "mention"),
                (3, "2", "mention"),
                (6, "2", "mention"),
                (7, "9", "annex"),
            ],
        )
        self.assertEqual(
            list(comparable(cn, pt)), [("2", "2:1,2:1", "2:1,3:2"), ("3", "5:2", "6:2")]
        )
        self.assertEqual(substitution("2:1,2:1", "2:1,3:2"), ("1", "2"))
        self.assertIsNone(substitution("2:1,2:2", "2:2,3:1"))
        self.assertIsNone(substitution("2:1,2:1", "2:2,3:3"))
        self.assertFalse(list(comparable(cn, dict(reversed(pt.items())))))
        self.assertFalse(align({"2": [1, 2]}, [(3, "1", "mention")]))
        self.assertEqual(
            structure(["第三條", "一. 條文", "二. 下一款"])[-1], ("P", "2", 1, 3)
        )

    def test_embedded_provisions(self):
        for lang, opening, referral, end in [
            ("cn", "“第二十八-A條", "依據本法律第一百五十一條。", "條文。”"),
            (
                "pt",
                "«Artigo 9-A.º",
                "Nos termos do artigo 8.º da presente lei.",
                "Fim.»",
            ),
            (
                "pt",
                "Com a seguinte redacção: «Texto",
                "Artigo 8.º da presente lei.",
                "Fim.»",
            ),
        ]:
            blocks = [opening, referral, end, "Artigo 3.º", "1. Texto"]
            self.assertEqual(list(quotations(blocks)), [1, 2, 3])
            self.assertEqual([k for k, *_ in structure(blocks)], ["A", "P"])
            result = metrics(blocks, lang, structure(blocks), [])
            self.assertEqual(result[1][0][2], "quoted")
            self.assertFalse(result[3])

    def test_time_amount_and_rate(self):
        a = metrics(["十日內，澳門元五萬元，百分之十五"], "cn", [], [])[0]
        b = metrics(["10 dias, 50 000 patacas, 15%"], "pt", [], [])[0]
        self.assertEqual(a["money"], ["50000"])
        self.assertEqual(a["rate"], ["15"])
        self.assertEqual(a["time"], ["10d"])
        self.assertFalse(list(compare(a, b)))
        b["rate"] = ["16"]
        self.assertEqual(list(compare(a, b)), [("rate", ["15"], ["16"])])

    def test_scope_shared_by_an_article_list(self):
        for cn, pt, wanted in [
            ("本法第十六條第三款", "n.º 3 do artigo 16.º da presente lei", ["16"]),
            (
                "本法律第一條第二款、第三條第一款及第二款，以及第四條第一款",
                "n.º 2 do artigo 1.º, nos n.os 1 e 2 do artigo 3.º e no n.º 1 do artigo 4.º da presente lei",
                ["1", "3", "4"],
            ),
            (
                "本法律第十四條及第十六條",
                "artigos 14.º e 16.º da presente lei",
                ["14", "16"],
            ),
            (
                "本法律第四條、第六條至第九條",
                "artigos 4.º, 6.º a 9.º da presente lei",
                ["4", "6", "9"],
            ),
            (
                "本行政法規第七條至第十條及第十二條至第十五條",
                "artigos 7.º a 10.º e 12.º a 15.º do presente regulamento administrativo",
                ["7", "10", "12", "15"],
            ),
            (
                "本法律第七條第一款至第六款、第八條及第十條",
                "n.os 1 a 6 do artigo 7.º, os artigos 8.º e 10.º da presente lei",
                ["7", "8", "10"],
            ),
            (
                "本法律第二-A條及第三條-B",
                "artigos 2-A.º e 3.º-B da presente lei",
                ["2-A", "3-B"],
            ),
        ]:
            for lang, text in [("cn", cn), ("pt", pt)]:
                results = metrics([text], lang, [], [])[0]
                self.assertEqual(results["self"], wanted, text)
        for lang, text in [
            ("cn", "本法律第二條及第3/2000號法律第一條。"),
            ("pt", "artigo 2.º da presente lei e artigo 1.º da Lei n.º 3/2000."),
        ]:
            self.assertEqual(metrics([text], lang, [], [])[0]["self"], ["2"])

        self.assertEqual(metrics(["基本法第八條"], "cn", [], [])[0].get("self", []), [])

    def test_decimal_normalisation(self):
        from analysis import rates

        self.assertEqual(
            list(rates("百分之零點一零、百分之十、百分之零點零五")),
            ["0.1", "10", "0.05"],
        )
        self.assertEqual(list(rates("0,10% 10.00% 0.050%")), ["0.1", "10", "0.05"])

    def test_definitions(self):
        self.assertEqual(
            terms(["“甲項”：包括乙項", "“乙項”：不含甲項"]), [("乙項", "甲項", 2, 1)]
        )

        self.assertEqual(terms(["«1C» significa 1C4", "«1C4» significa 1C45"]), [])
        self.assertEqual(
            terms(
                [
                    "O termo «sociedade cotada» significa bolsa de valores reconhecida",
                    "O termo «bolsa de valores reconhecida» significa sociedades cotadas",
                ]
            ),
            [("bolsa de valores reconhecida", "sociedade cotada", 2, 1)],
        )

    def test_dates_and_status(self):
        from dates import explicit
        from status import classify, read_status

        self.assertEqual(
            explicit(["本法律自二零二七年六月一日起生效。"], "cn"), [(1, "2027-06-01")]
        )
        self.assertEqual(
            explicit(
                ["A presente lei entra em vigor no dia 1 de Junho de 2027."], "pt"
            ),
            [(1, "2027-06-01")],
        )
        self.assertEqual(
            explicit(
                ["本法律自公布翌日起生效。", "本法律自二零二七年二月三十日起生效。"],
                "cn",
            ),
            [],
        )
        self.assertEqual(classify("部份生效"), "partial")
        self.assertEqual(classify("不生效"), "ceased")
        self.assertEqual(
            classify("生效 （生效期間：2027-01-01 - 2028-12-31）"), "in_force_label"
        )
        self.assertEqual(
            read_status(
                '<main><div class="list-title">生效狀況</div><div>已廢止</div></main>'.encode()
            )[2],
            "已廢止",
        )

    def test_republication(self):
        from dates import explicit
        from parse import annex_start

        cn = [
            "第一條",
            "附件三",
            "第一條",
            "本法律於一九九三年一月一日生效。",
            "本法令自一九七八年六月一日起生效。",
        ]
        pt = [
            "Artigo 1.º",
            "ANEXO III",
            "Artigo 1.º",
            "A presente lei entra em vigor em 1 de Janeiro de 1993.",
            "O presente decreto-lei entrará em vigor em 1 de Junho de 1978.",
        ]
        for blocks, lang in [(cn, "cn"), (pt, "pt")]:
            nodes = structure(blocks)
            ds = explicit(blocks, lang)
            self.assertEqual(ds, [(4, "1993-01-01"), (5, "1978-06-01")])
            self.assertFalse([d for pos, d in ds if pos < annex_start(nodes, blocks)])
            self.assertFalse(metrics(blocks, lang, nodes, [])[3])

    def test_rules(self):
        self.assertEqual(sorted({r[0] for r in rules()}), list(range(1, 146)))
        for _, mode, literals, c, p in rules():
            self.assertTrue(mode and literals and c and p)
            self.assertTrue(all(a and b for a, b, _ in literals))

    @unittest.skipUnless(os.environ.get("TEST_LEAN"), "requires built Lean")
    def test_identical_binary(self):
        with tempfile.TemporaryDirectory() as d:
            old = roundtrip.ROOT
            roundtrip.ROOT = Path(d)
            self.addCleanup(setattr, roundtrip, "ROOT", old)
            p = Path(d) / "data"
            p.write_bytes(bytes(range(256)) * 100)
            self.assertEqual(list(roundtrip.verify([p]))[0][1], 25600)
            name = "X"
            raw = b"abc"
            with self.assertRaises(ValueError):
                roundtrip.compile_and_compare(
                    {name: (raw, roundtrip.code(b"abd", name))}
                )
