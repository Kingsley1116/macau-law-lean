"""Regression tests for wrong sections and one-to-one historical PDF associations."""

import os
from pathlib import Path
import subprocess
import sys
import unittest
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from catalogue import short_title, page_overlap
from fallback import paired_original, supplement_notice
from harvest import error_page, norm, pending_partition, save_partition
from legacy import align, common_pdf, pdf_index
from targets import inspect, index, published, check_row

BASE = "https://bo.dsaj.gov.mo/bo/ii/2011/43/despce.asp"
PDF = "https://images.bo.dsaj.gov.mo/bo/ii/99/50/sactc-30-99.pdf"


class Sources(unittest.TestCase):
    def test_same_date_and_heading_require_shared_original(self):
        issue = BASE.replace("despce.asp", "bo43.asp")
        r = dict(
            lang="pt",
            title="Rectificação",
            state="ambiguous",
            issue_fragment="",
            url=issue,
            issue="43 2011/10/26",
        )
        cn = dict(
            r,
            lang="cn",
            url=issue.replace(".asp", "_cn.asp"),
            state="stored",
            via="abstract",
            source=BASE.replace(".asp", "_cn.asp"),
        )
        with (
            patch("fallback.other_language", return_value=BASE),
            patch(
                "fallback.issue_links",
                return_value={"rectificacao": {BASE, BASE + "?b"}},
            ),
            patch("fallback.fetch", return_value=True),
            patch("fallback.inspect", return_value=("matched", BASE, r["title"])),
            patch("fallback.published", return_value="2011-10-26"),
            patch("fallback.original", return_value=PDF) as pdf,
        ):
            self.assertEqual(paired_original(r, cn), BASE)
            self.assertFalse(paired_original(r, dict(cn, via="redirect")))
            pdf.side_effect = [PDF, PDF.replace("-30-", "-31-")]
            self.assertFalse(paired_original(r, cn))

    def test_notice_in_dated_supplement(self):
        summary = "公告一則，關於公佈選民登記法的新舊條文編號對照表。"
        item = f"<p>行政長官辦公室佈告：</p><ul><li><a href='notice_cn.asp#gce'>{summary}</a></li></ul>"
        section = "<a name='sup'></a>" + item + "<p>刊登日期：2009年3月13日</p>"
        other = "<a name='sup2'></a>" + item + "<p>刊登日期：2009年3月14日</p>"
        folder = "https://bo.dsaj.gov.mo/bo/ii/2009/10/"
        cn = dict(
            id="1",
            lang="cn",
            title="行政長官辦公室",
            summary="行政長官辦公室 , " + summary,
            source="",
            issue="第10期, 第二組, 副刊, 2009/03/13",
            issue_problem="wrong-date",
            issue_fragment="sup",
            url=folder + "bo10_cn.asp",
        )
        pt = dict(
            id="1",
            lang="pt",
            state="stored",
            source=folder + "notice.asp#gce",
            issue="B.O. 2009/03/13",
            issue_fragment="sup",
            url=folder + "bo10.asp",
        )
        target = folder + "notice_cn.asp#gce"
        with (
            patch(
                "fallback.source",
                return_value=(section + other, {"sup": [0], "sup2": [len(section)]}),
            ) as source,
            patch("fallback.other_language", return_value=target.split("#")[0]),
            patch("fallback.fetch", return_value=True),
            patch("fallback.inspect", return_value=("unconfirmed", target, "")),
        ):
            self.assertEqual(supplement_notice(cn, pt), target)
            self.assertFalse(
                supplement_notice(dict(cn, summary=cn["summary"] + "公告"), pt)
            )
            self.assertFalse(
                supplement_notice(cn, dict(pt, source=folder + "notice.asp#other"))
            )
            self.assertFalse(
                supplement_notice(
                    dict(cn, issue_fragment="sup2"), dict(pt, issue_fragment="sup2")
                )
            )
            source.return_value = (section + item, {"sup": [0]})
            self.assertFalse(supplement_notice(cn, pt))

    def test_metadata_race(self):
        with tempfile.TemporaryDirectory() as t:
            source = Path(t) / "resolved"
            out = Path(t) / "pdf"
            source.write_text('[{"id":"1"}]')
            stamp, rows = pending_partition(source, out)
            source.write_text('[{"id":"2"}]')
            newer = stamp + 2_000_000_000
            os.utime(source, ns=(newer, newer))
            save_partition(out, stamp, rows)
            updated, pending = pending_partition(source, out)
            self.assertEqual(pending, [{"id": "2"}])
            save_partition(out, updated, pending)
            self.assertIsNone(pending_partition(source, out))
            revision = newer + 1_000_000
            self.assertEqual(
                pending_partition(source, out, revision), (revision, pending)
            )
            save_partition(out, revision, pending)
            self.assertIsNone(pending_partition(source, out, revision))
            self.assertFalse(out.with_suffix(".part").exists())

    def test_interstitial(self):
        self.assertTrue(
            error_page(b"<html><title>Firewall Captcha Authentication</title>")
        )
        self.assertTrue(error_page(b"<title>503 Service unavailable</title>"))
        self.assertFalse(error_page(b"<title>Boletim Oficial</title><p>403, Error</p>"))

    def test_translated_notice_is_not_a_body(self):
        from locations import follow

        dest = BASE.replace("despce.asp", "order_cn.asp")
        row = dict(
            id="15967",
            lang="cn",
            title="聯合批示",
            issue="《公報》第22期, 第一組, 1998/06/01",
        )
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("locations.file", return_value=Path(tmp) / "redirect") as path,
            patch(
                "locations.inspect", return_value=("matched", dest, row["title"])
            ) as inspection,
            patch("locations.published", return_value="1998-06-01") as date,
            patch(
                "locations.other_language", return_value=dest.replace("_cn.asp", ".asp")
            ) as link,
            patch("locations.document", return_value=([], [], "no-version")),
        ):
            path.return_value.write_bytes(
                b'<meta http-equiv="Refresh" content="0; URL=order_cn.asp">'
            )
            self.assertEqual(follow(BASE, row), dest)
            self.assertFalse(follow(BASE, dict(row, lang="pt")))
            self.assertFalse(follow(BASE, dict(row, issue="1998/06/02")))
            inspection.return_value = ("unconfirmed", dest, "")
            self.assertFalse(follow(BASE, row))
            inspection.return_value = ("matched", dest, row["title"])
            date.return_value = ""
            self.assertFalse(follow(BASE, row))
            date.return_value = "1998-06-01"
            link.return_value = ""
            self.assertFalse(follow(BASE, row))

    def test_immediate_redirect_only(self):
        from harvest import refresh

        template = '<html><meta http-equiv="Refresh" content="0; URL={}"></html>'
        self.assertEqual(
            refresh(BASE, template.format("item.asp#75").encode()),
            BASE.replace("despce.asp", "item.asp#75"),
        )
        for bad in (
            "https://example.com/bo/a",
            BASE,
            "/outside/bo/a",
            "?item=1",
            "#here",
        ):
            self.assertEqual(refresh(BASE, template.format(bad).encode()), "")
        for bad in (
            template + template,
            template.replace("0;", "2;"),
            template + "<script></script>",
        ):
            self.assertEqual(
                refresh(BASE, bad.format("item.asp", "two.asp").encode()), ""
            )

    def test_repeat_must_be_metadata_and_adjacent_title(self):
        from parse import repeated_heading

        text = (
            "<table class='ficha'><table class='fichatopcn'><a name='24'>公報</a></table>"
            "</table><h2>第24/SASC/2000號社會文化司司長批示</h2> <h3><a name='24'>第24/SASC/2000號批示</a></h3>"
        )

        def repeated(s):
            return repeated_heading(s, "24", s.index("<a "), s.rindex("<a "))

        self.assertTrue(repeated(text))
        self.assertFalse(repeated(text.replace("<h3>", "<p>body</p><h3>")))
        self.assertFalse(
            repeated(text.replace("第24/SASC/2000號批示", "第24/SASC/2001號批示"))
        )
        self.assertFalse(repeated(text.replace("fichatopcn", "body")))

    def test_named_official_notices_stay_separate(self):
        from parse import document

        base = BASE.replace("despce.asp", "avisosoficiais.asp")
        title = "Despacho n.º 65/2000"
        s = (
            '<h3><a name="ccac1">Despacho n.º 64/2000</a></h3><p>First</p>'
            '<h3><a name="ccac2">' + title + "</a></h3><p>Second</p>"
            '<hr><h3><a name="ca">Other department</a></h3><p>Third</p>'
        )
        a = {
            key: [s.index('<a name="' + key + '"')] for key in ("ccac1", "ccac2", "ca")
        }
        for fn in (index, published):
            fn.cache_clear()
            self.addCleanup(fn.cache_clear)
        with (
            patch("targets.source", return_value=(s, a)),
            patch("parse.source", return_value=(s, a)),
        ):
            self.assertEqual(
                inspect(base + "#ccc65", "pt", title)[:2], ("heading", base + "#ccac2")
            )
            self.assertEqual(inspect(BASE + "#ccc65", "pt", title)[1], "")
            self.assertEqual(document(base + "#ccac2", "pt", [])[0], [title, "Second"])

    def test_national_annex_five_is_separate_from_aviso_five(self):
        from parse import document

        base = "https://bo.dsaj.gov.mo/bo/i/1999/01/aviso05.asp"
        title = "Comissão da Lei Básica da RAEM"
        full = title.replace("RAEM", "Região Administrativa Especial de Macau")
        s = (
            '<a name="5">B.O.</a><h2>Aviso n.º 5/1999</h2><p>Notice</p>'
            '<h3><a name="4">Quatro</a></h3><p>Fourth</p>'
            '<h3><a name="A5">' + full + "</a></h3><p>Fifth</p>"
            '<h3><a name="6">Seis</a></h3><p>Sixth</p>'
        )
        a = {k: [s.index('<a name="' + k + '"')] for k in ("5", "4", "A5", "6")}
        for fn in (index, published):
            fn.cache_clear()
            self.addCleanup(fn.cache_clear)
        with (
            patch("targets.source", return_value=(s, a)),
            patch("parse.source", return_value=(s, a)),
        ):
            row = dict(lang="pt", state="stored", title=title, source=base + "#5")
            self.assertTrue(check_row(row))
            self.assertEqual(row["listed_source"], base + "#5")
            self.assertEqual(row["observed"], "Aviso n.º 5/1999")
            self.assertEqual(row["source"], base + "#A5")
            self.assertFalse(check_row(row))
            self.assertEqual(inspect(row["source"], "pt", title)[0], "matched")
            self.assertEqual(document(base + "#4", "pt", [])[0], ["Quatro", "Fourth"])
            self.assertEqual(document(row["source"], "pt", [])[0], [full, "Fifth"])
            self.assertEqual(inspect(BASE + "#5", "pt", title)[1], BASE + "#5")

    def test_shared_scan_decoded_once_per_snapshot(self):
        from parse import pdf_text, source

        for fn in (source, pdf_text):
            fn.cache_clear()
            self.addCleanup(fn.cache_clear)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "file"
            path.write_bytes(b"%PDF scan A")
            with (
                patch("parse.file", return_value=path),
                patch("parse.subprocess.run") as run,
            ):
                run.return_value.stdout = b"first"
                for lang in ("cn", "pt"):
                    self.assertEqual(source(PDF, lang), ("first", {}))
                self.assertEqual(run.call_count, 1)
                source.cache_clear()
                path.write_bytes(b"%PDF scan B")
                run.return_value.stdout = b"second"
                self.assertEqual(source(PDF, "pt"), ("second", {}))
                self.assertEqual(run.call_count, 2)

    def test_shared_scan_requires_reviewed_page_and_both_digests(self):
        from shared import HTML_SHA256, PDF_SHA256, references

        item, host = ("18364", "pt"), ("18319", "pt")
        row = dict(
            state="stored", source=BASE, issue="1999/12/20", sha256=HTML_SHA256[host]
        )
        editions = {item: dict(row, source=BASE + "#A5"), host: row}
        files = {host: PDF_SHA256["18319"]}
        self.assertEqual(references(editions, files)[item].page, 41)
        self.assertFalse(references(editions, {host: "changed"}))
        self.assertFalse(references(editions, {**files, item: "own-pdf"}))
        for field, replacement in (
            ("source", BASE + "#5"),
            ("issue", "2000/01/01"),
            ("state", "unresolved"),
            ("sha256", "changed"),
        ):
            with self.subTest(field=field):
                changed = dict(editions[item], **{field: replacement})
                self.assertFalse(references({item: changed, host: row}, files))

    def test_issue_pdf_must_be_same_issue_with_verified_date(self):
        from pdf_sources import alternative

        url = "https://images.bo.dsaj.gov.mo/bo/ii/2011/43/despce-327-2011.pdf"
        r = dict(
            state="stored",
            title="Despacho n.º 327/2011",
            lang="pt",
            url=BASE.replace("despce.asp", "bo43.asp"),
            source=BASE + "#327",
            issue="2011/10/26",
        )
        with (
            patch("pdf_sources.linked_pdf", return_value=url) as linked,
            patch("pdf_sources.published", return_value="2011-10-26") as day,
            patch(
                "pdf_sources.inspect", return_value=("matched", r["source"], "")
            ) as check,
        ):
            self.assertEqual(alternative(r, ""), url)
            self.assertEqual(alternative(dict(r, state="unresolved"), ""), "")
            self.assertEqual(alternative(dict(r, issue="2011/10/25"), ""), "")
            linked.return_value = url.replace("/43/", "/42/")
            self.assertEqual(alternative(r, ""), "")
            linked.return_value = url
            check.return_value = ("unconfirmed", r["source"], "")
            self.assertEqual(alternative(r, ""), "")
            day.return_value = ""
            self.assertEqual(alternative(r, ""), "")

    def test_anchors(self):
        title = "Despacho do Chefe do Executivo n.º 327/2011"
        s = '<a name="326"></a><h2>Despacho do Chefe do Executivo n.º 326/2011</h2>'
        s += '<a name="327"></a><h2>' + title + "</h2>"
        with patch(
            "targets.source", return_value=(s, {"326": [0], "327": [s.rfind("<a")]})
        ):
            index.cache_clear()
            self.addCleanup(index.cache_clear)
            self.assertEqual(
                inspect(BASE + "#326", "pt", title)[:2], ("heading", BASE + "#327")
            )
            self.assertEqual(inspect(BASE + "#327", "pt", title)[0], "matched")
            other = title.replace("327", "330")
            self.assertEqual(
                inspect(BASE + "#326", "pt", other)[:2], ("wrong-number", "")
            )
            self.assertEqual(
                inspect(BASE + "#331", "pt", other)[:2], ("invalid-fragment", "")
            )

    def test_ambiguous_marker(self):
        s = '<a name="1"></a><h2>第1號法律</h2><a name="1"></a><h2>第1號法律</h2>'
        with patch("targets.source", return_value=(s, {"1": [0, s.rfind("<a")]})):
            index.cache_clear()
            self.addCleanup(index.cache_clear)
            self.assertEqual(
                inspect(BASE + "#1", "cn", "第1號法律")[:2], ("invalid-fragment", "")
            )

    def test_publication_disambiguates_generic_title(self):
        text = (
            "<table class='fichatop'><a name='1'></a></table>"
            "<p>Publicado em:</p><p>2015.7.13</p><h2>Rectificação</h2>"
        )
        with patch("targets.source", return_value=(text, {"1": [text.index("<a")]})):
            for fn in [index, published]:
                fn.cache_clear()
                self.addCleanup(fn.cache_clear)
            title = "Rectificação"
            self.assertEqual(inspect(BASE, "pt", title, "2015/07/13")[0], "matched")
            row = dict(
                title=title, state="stored", source=BASE, lang="pt", issue="2015/09/07"
            )
            self.assertTrue(check_row(row))
            self.assertEqual(
                (row["issue_problem"], row["observed"]), ("wrong-date", "2015-07-13")
            )
            self.assertEqual((row["listed_source"], row["source"]), (BASE, ""))

    def test_shared_url_without_fragment(self):
        s = "".join(
            f"<table class='fichatopcn'><a name='{n}'></a></table><h2>第{n}號批示</h2>"
            for n in [1, 2]
        )
        with patch(
            "targets.source",
            return_value=(s, {"1": [s.index("<a")], "2": [s.rindex("<a")]}),
        ):
            index.cache_clear()
            self.addCleanup(index.cache_clear)
            self.assertEqual(
                inspect(BASE, "cn", "第1號批示")[:2], ("heading", BASE + "#1")
            )
            self.assertEqual(inspect(BASE, "cn", "第3號批示")[:2], ("shared-page", ""))

    def test_matching_abstract_must_be_unique(self):
        from fallback import by_abstract

        a = '<li><a href="a.asp">更正</a>第117/2015號行政長官批示的葡文本。</li>'
        b = '<li><a href="b.asp">更正</a>第453/2014號行政長官批示。</li>'
        summary = "更正 , 更正第453/2014號行政長官批示。"
        self.assertTrue(by_abstract(BASE, a + b, "更正", summary).endswith("/b.asp"))
        self.assertFalse(
            by_abstract(BASE, a + b + b.replace("b.asp", "c.asp"), "更正", summary)
        )
        self.assertFalse(by_abstract(BASE, a, "更正", summary))
        self.assertFalse(by_abstract(BASE, a + b, "更正", "更正"))

    def test_scan_decision_depends_on_link_and_bytes(self):
        import hashlib
        import scan_checks

        r = dict(
            id="pt1-1",
            lang="pt",
            issue="1999/12/17",
            title="Despacho n.º 1/99",
            url=BASE,
            state="stored",
            source=PDF,
        )
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "source"
            p.write_bytes(b"reviewed scan")
            decision = dict(
                sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                page="3",
                printed_page="42",
                heading="Despacho n.º 1/99",
                decision="match",
            )
            key = scan_checks.key(r), PDF
            with (
                patch("scan_checks.file", return_value=p),
                patch("scan_checks.checks", return_value={key: decision}),
            ):
                for change in (
                    dict(id="99"),
                    dict(title="Despacho n.º 11/99"),
                    dict(source=PDF + "#other"),
                    dict(lang="cn"),
                    dict(issue="1999/12/18"),
                ):
                    other = dict(r, **change)
                    self.assertFalse(scan_checks.apply(other))
                    self.assertNotIn("scan", other)
                good = dict(r)
                self.assertFalse(scan_checks.apply(good))
                self.assertEqual((good["scan"]["page"], good["source"]), (3, PDF))
                decision.update(decision="mismatch", heading="Despacho n.º 2/99")
                wrong = dict(r)
                self.assertTrue(scan_checks.apply(wrong))
                self.assertEqual(
                    (
                        wrong["state"],
                        wrong["source"],
                        wrong["listed_source"],
                        wrong["observed"],
                    ),
                    ("unlinked", "", PDF, "Despacho n.º 2/99"),
                )
                decision.update(decision="match")
                p.write_bytes(b"replacement scan")
                self.assertTrue(scan_checks.apply(r))
                self.assertEqual(r["scan"], {"scan": "changed"})
                self.assertFalse(r["source"] or r["observed"])

    def test_issue_page_is_specific_to_document_url_and_bytes(self):
        from scan_checks import starts, start

        (doc, url, digest), mark = next(iter(starts().items()))
        self.assertTrue(start(doc, url, digest) == mark and mark["page"] >= 1)
        self.assertIsNone(start("not-this-document", url, digest))
        self.assertIsNone(start(doc, PDF, digest))
        self.assertIsNone(start(doc, url, "0" * 64))

    def test_distinct_language_starts_for_one_issue(self):
        from scan_checks import starts, start

        k, url, sha = next(k for k in starts() if k[0] == "12715:pt")
        self.assertEqual(start("12715", url, sha, "cn")["page"], 20)
        self.assertEqual(start("12715", url, sha, "pt")["page"], 15)
        self.assertIsNone(start("12715", url, sha))
        self.assertIsNone(start("12715", url, "0" * 64, "pt"))

    def test_web_page_survives_a_bad_issue_scan(self):
        import hashlib
        import scan_checks

        doc = dict(
            id="9",
            title="Portaria n.º 1/99",
            lang="pt",
            url=BASE,
            issue="1999/10/10",
            state="stored",
            source=BASE + "#1",
        )
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "scan"
            p.write_bytes(b"first scan")
            row = dict(
                sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                decision="partial",
                page="2",
                printed_page="67",
                heading="Portaria",
            )
            with (
                patch("scan_checks.file", return_value=p),
                patch(
                    "scan_checks.checks",
                    return_value={(scan_checks.key(doc), PDF): row},
                ),
            ):
                self.assertEqual(scan_checks.secondary(doc, PDF)["scan"], "partial")
                self.assertIsNone(scan_checks.secondary(dict(doc, lang="cn"), PDF))
                self.assertIsNone(scan_checks.secondary(doc, PDF + "other"))
                p.write_bytes(b"replaced scan")
                self.assertEqual(scan_checks.secondary(doc, PDF)["scan"], "changed")
                self.assertEqual((doc["source"], doc["state"]), (BASE + "#1", "stored"))

    def test_volume_requires_link_and_exact_supplement(self):
        from volumes import select

        base = "https://bo.dsaj.gov.mo/bo/ii/99/50/bo50_cn.asp"
        issue = "《公報》第50期, 第二組, 副4刊, 1999/12/17"
        pdf = "https://images.bo.dsaj.gov.mo/bo/ii/99/50/bo-ii-50-sup4-99.pdf"
        links = [(pdf, "全文版本PDF"), (pdf.replace("-sup4", ""), "全文版本PDF")]
        anchors = {"sup4": [300]}
        self.assertEqual(select(base, "cn", "sup4", issue, links, anchors), pdf)
        self.assertEqual(
            select(
                base.replace("_cn", ""),
                "pt",
                "sup4",
                "B.O. n.º: 50, II Série, Sup.4, 1999/12/17",
                [(pdf, "Versão Integral PDF")],
                anchors,
            ),
            pdf,
        )
        for bad in ("50期", "第二組", "副4刊", "1999", "12/17"):
            self.assertFalse(
                select(base, "cn", "sup4", issue.replace(bad, "0"), links, anchors)
            )
        self.assertFalse(select(base, "cn", "", issue, links, anchors))
        self.assertFalse(select(base, "cn", "sup4", issue, links[1:], anchors))
        self.assertFalse(select(base, "cn", "sup4", issue, links, {"sup4": [1, 5]}))
        self.assertFalse(select(base, "cn", "sup4", issue, [(pdf, "批示")], anchors))
        self.assertFalse(
            select(
                base,
                "cn",
                "sup4",
                issue,
                [(pdf.replace("ii/99/", "ii/98/"), "全文版本PDF")],
                anchors,
            )
        )

    def test_historical_bold_heading_is_separate_from_later_citations(self):
        for name, other in [
            ("第12/GM/92號批示", "第146/GM/91號批示"),
            ("Despacho n.º 12/GM/92", "Despacho n.º 146/GM/91"),
        ]:
            s = f'<li><a href="{PDF}"><img></a><b>{name}</b> 關於選舉，撤銷<strong>{other}</strong></li>'
            self.assertEqual(pdf_index(BASE, s), {norm(name): {PDF}})
            self.assertNotIn(norm(name), pdf_index(BASE, s.replace("<b>", "見<b>")))
            self.assertNotIn(
                norm(name), pdf_index(BASE, s.replace("</a><b>", "</a></li><li><b>"))
            )

    def test_full_stop_after_the_bold_serial(self):
        title = "Despacho n.º 202/GM/89"
        row = f'<li><b><a href="{PDF}"><img></a>{title}</b>. respeitante ao pedido, em Coloane.</li>'
        self.assertEqual(pdf_index(BASE, row), {norm(title): {PDF}})
        self.assertNotIn(
            norm(title), pdf_index(BASE, row.replace(". respeitante", ".1 respeitante"))
        )

    def test_title_does_not_stop_in_the_middle_of_a_printed_year(self):
        row = f'<li><a href="{PDF}"><img></a><b>Despacho n.º 6/SAAEJ/9</b>5, que subdelega...</li>'
        self.assertEqual(pdf_index(BASE, row), {norm("Despacho n.º 6/SAAEJ/95"): {PDF}})

    def test_freestanding_title_needs_adjacent_abstract(self):
        title = "Portaria n.º 221/89/M"
        label = f'<b><a href="{PDF}"><img></a>{title}:</b>'
        abstract = "<ul><li>Aprova o orçamento.</li></ul>"
        self.assertEqual(pdf_index(BASE, label + abstract), {norm(title): {PDF}})
        for wrong in (
            label,
            label + "<hr>" + abstract,
            label.replace(":</b>", "</b>") + abstract,
        ):
            self.assertNotIn(norm(title), pdf_index(BASE, wrong))

    def test_historical_issue(self):
        self.assertEqual(
            short_title("第30/SACTC/99號批示, 摘要。"), "第30/SACTC/99號批示"
        )
        for title in ["第30/SACTC/99號批示", "Despacho n.º 30/SACTC/99"]:
            html = f'<li><a href="{PDF}"><img></a><b>{title}</b>, ...</li>'
            html += '<li><a href="https://example.org/other.pdf">outside</a></li>'
            html += f'<p><a href="{PDF}">Boletim Oficial</a></p>'
            self.assertEqual(pdf_index(BASE, html), {norm(title): {PDF}})

    def test_missing_list_row_requires_unique_full_serial_and_link(self):
        from counterparts import entry

        url = BASE.replace("despce.asp", "lei07.asp")
        row = '<p><a href="lei07.asp">Lei n.º 7/86/M:</a></p><ul><li>Resumo.</li></ul>'
        with patch("counterparts.source", return_value=(row, {})):
            self.assertEqual(
                entry(BASE, "pt", url, "第7/86/M號法律"),
                ("Lei n.º 7/86/M", "Lei n.º 7/86/M: Resumo."),
            )
            self.assertIsNone(entry(BASE, "pt", url, "第7/86號法律"))
            self.assertIsNone(entry(BASE, "pt", url + "#one", "第7/86/M號法律"))
            self.assertIsNone(entry(BASE, "pt", url, "法律"))
        with patch("counterparts.source", return_value=(row + row, {})):
            self.assertIsNone(entry(BASE, "pt", url, "第7/86/M號法律"))

    def test_overlap_requires_an_identical_numbered_row(self):
        r = dict(
            id="20270",
            lang="cn",
            title="第9/2002號批示",
            summary="摘要",
            issue="日期",
            url=BASE,
        )
        self.assertTrue(page_overlap(r, r))
        for field in ("title", "summary", "url", "id", "issue", "lang"):
            self.assertFalse(page_overlap(r, {**r, field: r[field] + "2"}))
        old = dict(r, id="cn10-100")
        self.assertTrue(page_overlap(old, dict(old, id="cn11-1")))
        self.assertFalse(
            page_overlap(dict(old, title="更正"), dict(old, id="cn11-1", title="更正"))
        )

    def test_historical_print_without_issue_link(self):
        cn = dict(
            lang="cn",
            title="第1420號立法性法規",
            issue="《公報》第26期1958/06/28",
            url="",
            source="",
            state="unlinked",
        )
        pt = dict(
            cn,
            lang="pt",
            title="Diploma Legislativo n.º 1420",
            issue="B.O. n.º: 261958/06/28",
        )

        def pair(right):
            return {"cn448-1": {"cn": cn}, "pt448-1": {"pt": right}}

        self.assertEqual(len(align(pair(pt))), 2)
        for field, value in [
            ("issue", "B.O. n.º: 271958/06/28"),
            ("issue", "B.O. n.º: 261958/06/29"),
            ("issue", "B.O. n.º: 26, Sup. 1958/06/28"),
            ("title", "Diploma Legislativo n.º 1421"),
            ("title", "Decreto Provincial n.º 1420"),
            ("issue_fragment", "sup"),
        ]:
            self.assertFalse(align(pair({**pt, field: value})))

    def test_no_pair_by_position(self):
        item = dict(state="stored", source=PDF, issue="1999/12/17")
        cn = dict(item, title="第30/SACTC/99號批示")
        pt = dict(item, title="Despacho n.º 30/SACTC/99")
        for field, wrong in [
            ("title", "Despacho n.º 31/SACTC/99"),
            ("source", PDF + ".old"),
            ("issue", "1999/12/16"),
            ("state", "unavailable"),
        ]:
            self.assertFalse(common_pdf(cn, {**pt, field: wrong}))
        rows = {"cn279-39": {"cn": cn}, "pt279-39": {"pt": pt}}
        ambiguous = {**rows, "cn279-40": {"cn": cn}}
        self.assertFalse(align(ambiguous))
        self.assertEqual(len(ambiguous), 3)
        aliases = align(rows)
        self.assertEqual(len(rows), 1)
        self.assertEqual(aliases["cn279-39"], aliases["pt279-39"])
        self.assertTrue(aliases["cn279-39"].startswith("pdf-"))

    def test_dated_portaria_requires_identical_abstract(self):
        from copy import deepcopy
        from legacy import publication

        title = "Portaria Provincial (1892.05.19)"
        shared = dict(
            title=title,
            summary=title + ", Approvando os estatutos da associação.",
            url="",
            state="unlinked",
            source="",
        )
        cn = dict(shared, lang="cn", issue="《公報》第20期1892/05/19")
        pt = dict(shared, lang="pt", issue="B.O. n.º: 201892/05/19")
        pairs = {"cn462-1": {"cn": cn}, "pt462-8": {"pt": pt}}
        self.assertEqual(len(align(deepcopy(pairs))), 2)
        self.assertIsNone(publication(dict(cn, summary=title + ", ")))
        self.assertIsNone(publication(dict(cn, issue="《公報》第20期1892/05/18")))
        self.assertNotEqual(
            publication(cn), publication(dict(pt, summary=pt["summary"] + " Anexo."))
        )
        self.assertNotEqual(
            publication(cn), publication(dict(pt, issue="B.O. n.º: 211892/05/19"))
        )
        pairs["pt462-9"] = {"pt": dict(pt)}
        self.assertFalse(align(pairs))

    def test_missing_ordinance_cannot_borrow_decree_anchor(self):
        content = (
            '<a name="47302"></a><h2>Decreto n.º 47302</h2><h2>Portaria n.º 22 323</h2>'
        )
        with patch("targets.source", return_value=(content, {"47302": [0]})):
            index.cache_clear()
            self.assertEqual(
                inspect(BASE + "#22323", "pt", "Portaria n.º 22323")[0],
                "invalid-fragment",
            )
            self.assertEqual(
                inspect(BASE + "#47302", "pt", "Portaria n.º 22323")[:2],
                ("invalid-fragment", ""),
            )
            self.assertEqual(
                inspect(BASE + "#47302", "pt", "Decreto n.º 47302")[0], "matched"
            )
            index.cache_clear()

    def test_pair_by_printed_identity(self):
        def versions():
            data = dict(
                state="unlinked", source="", issue="1999/12/17", issue_fragment="sup"
            )
            return {
                "cn1-7": {
                    "cn": dict(
                        data,
                        lang="cn",
                        url=BASE.replace(".asp", "_cn.asp"),
                        title="第6/1.1/99號批示",
                    )
                },
                "pt1-5": {
                    "pt": dict(data, lang="pt", url=BASE, title="Despacho n.º 6/1.1/99")
                },
            }

        pairs = versions()
        alias = align(pairs)
        self.assertEqual(len(pairs), 1)
        self.assertTrue(alias["cn1-7"].startswith("print-"))
        self.assertEqual(alias["cn1-7"], alias["pt1-5"])
        for cn, pt in [
            ("第27/91號共和國總統令", "Decreto do Presidente da República n.º 27/91"),
            ("第2/92號聲明。", "Declaração n.º 2/92"),
            ("議定書 8/93", "Protocolo 8/93"),
            ("第808/74號部令", "Portaria n.º 808/74"),
        ]:
            printed = versions()
            printed["cn1-7"]["cn"]["title"] = cn
            printed["pt1-5"]["pt"]["title"] = pt
            self.assertEqual(len(align(printed)), 2)
            conflict = versions()
            conflict["cn1-7"]["cn"]["title"] = cn
            conflict["pt1-5"]["pt"]["title"] = pt + "0"
            self.assertFalse(align(conflict))
        for field, value in [
            ("title", "Portaria n.º 6/1.1/99"),
            ("title", "Despacho n.º 6/1.2/99"),
            ("issue", "1999/12/16"),
            ("issue_fragment", "sup2"),
            ("url", BASE.replace("43/", "44/")),
        ]:
            conflict = versions()
            conflict["pt1-5"]["pt"][field] = value
            self.assertFalse(align(conflict), field)
        # Different files require the same independently checked printed
        # heading and page, in addition to all the publication tests above.
        for changes, accepted in [
            ({}, True),
            ({"heading": "another"}, False),
            ({"scan": "changed"}, False),
            ({"printed": "41"}, False),
            ({"printed": "-"}, False),
        ]:
            scans = versions()
            a = dict(
                scan="match", heading="Despacho n.º 6/1.1/99", printed="42", page=1
            )
            b = dict(a, page=3, **changes)
            scans["cn1-7"]["cn"].update(source=PDF, state="stored", scan=a)
            scans["pt1-5"]["pt"].update(
                source=PDF.replace(".pdf", "-pt.pdf"), state="stored", scan=b
            )
            self.assertEqual(bool(align(scans)), accepted)
        repeated = versions()
        repeated["42"] = dict(repeated["pt1-5"])
        self.assertFalse(align(repeated))

    def test_contents_page(self):
        from codes import linked_body

        url = "https://bo.dsaj.gov.mo/bo/i/2024/53/codfiscalcn/default.asp"
        good = '<a href="codfiscal0001.asp#t1a1">第一編</a><a href="codfiscal0001.asp#t2">第二編</a>'
        wrong = '<a href="../codfiscalpt/codfiscal0001.asp">Português</a><a href="lei24.asp">核准</a>'
        self.assertEqual(
            linked_body(url, "cn", good + wrong),
            url.replace("default", "codfiscal0001"),
        )
        self.assertFalse(linked_body(url, "pt", good))
        self.assertFalse(linked_body(url, "cn", wrong))
        self.assertFalse(linked_body(url, "cn", good + good.replace("0001", "0125")))
        self.assertFalse(linked_body(url.replace("default", "lei24"), "cn", good))

    def test_reciprocal_code_links_need_matching_article_sequence(self):
        from codes import paired_body

        cn = "https://bo.dsaj.gov.mo/bo/i/99/50/codpaccn/codpac001.asp"
        pt = cn.replace("codpaccn", "codpacpt")
        with (
            patch(
                "codes.other_language",
                side_effect=[pt, cn, pt, cn, pt.replace("/50/", "/51/")],
            ),
            patch("codes.file") as file,
            patch("codes.inspect", return_value=("matched", pt, "")),
            patch("codes.is_body", return_value=True),
            patch(
                "codes.document",
                side_effect=[
                    (["第一條", "第二條"], [], "html"),
                    (["Artigo 1.º", "Artigo 2.º"], [], "html"),
                    (["第一條", "第二條"], [], "html"),
                    (["Artigo 1.º", "Artigo 3.º"], [], "html"),
                ],
            ),
        ):
            file.return_value.exists.return_value = True
            self.assertEqual(paired_body(cn, "pt", "Código", ""), pt)
            self.assertFalse(paired_body(cn, "pt", "Código", ""))
            self.assertFalse(paired_body(cn, "pt", "Código", ""))

    def test_judgment_links_must_share_one_issue_row(self):
        from judgments import item

        caption = "<p>Tribunal de Contas:</p>"
        one = '<li><a href="aco.asp">Acórdão</a><a href="original.pdf">PDF</a></li>'
        page = caption + "<ul>" + one + "</ul>"
        with patch("judgments.source", return_value=(page, {})):
            self.assertEqual(
                item(BASE, "pt", "Tribunal de Contas"),
                (
                    BASE.replace("despce.asp", "aco.asp"),
                    BASE.replace("despce.asp", "original.pdf"),
                ),
            )
            self.assertIsNone(item(BASE, "pt", "Tribunal Superior de Justiça"))
        for bad in (
            page.replace("</ul>", one + "</ul>"),
            page.replace("</a><a", "</a></li><li><a"),
        ):
            with patch("judgments.source", return_value=(bad, {})):
                self.assertIsNone(item(BASE, "pt", "Tribunal de Contas"))

    def test_code_date_needs_its_own_adopting_supplement(self):
        from codes import same_supplement

        code = dict(
            lang="cn",
            issue_url=BASE,
            issue="1999/08/02",
            summary="《民法典》 , 第39/99/M號法令",
        )
        parent = dict(
            lang="cn",
            issue_url=BASE,
            issue="1999/08/03",
            title="第39/99/M號法令",
            issue_fragment="sup",
        )
        stamp = "1999-08-03"
        self.assertTrue(same_supplement(code, parent, stamp))
        for change in [
            dict(issue_url=BASE + "x"),
            dict(lang="pt"),
            dict(title="第40/99/M號法令"),
            dict(issue_fragment=""),
            dict(issue="1999/08/04"),
        ]:
            self.assertFalse(same_supplement(code, dict(parent, **change), stamp))
        self.assertFalse(same_supplement(code, parent, "1999-08-04"))
        self.assertFalse(
            same_supplement(dict(code, issue_fragment="sup2"), parent, stamp)
        )

    def test_code_approval_needs_two_unique_links_and_a_shared_scan(self):
        from codes import adoptions

        rows = []
        for l, title, prefix in [
            ("cn", "《民法典》", "核准"),
            ("pt", "Código Civil", "Aprova o "),
        ]:
            folder = "https://bo.dsaj.gov.mo/bo/i/99/31/codtest" + l + "/"
            rows.append(("2", l, title, title, folder + "codtest01.asp", folder, ""))
            rows.append(
                (
                    "3",
                    l,
                    "Decreto",
                    "Decreto, " + prefix + title,
                    folder + "declei39.asp",
                    "",
                    PDF,
                )
            )
        with patch("codes.source", return_value=('<a href="declei39.asp">39</a>', {})):
            self.assertEqual(list(adoptions(rows)), [("2", "3", PDF)])
            self.assertFalse(list(adoptions(rows[:-1])))
            self.assertFalse(list(adoptions(rows + [("4", *rows[1][1:])])))
            self.assertFalse(list(adoptions(rows[:-1] + [(*rows[-1][:-1], PDF + "x")])))
            self.assertFalse(
                list(
                    adoptions(
                        rows[:-1] + [(*rows[-1][:3], "Decreto, revoga", *rows[-1][4:])]
                    )
                )
            )
        with patch(
            "codes.source", return_value=('<a href="../cod2/declei39.asp">39</a>', {})
        ):
            self.assertFalse(list(adoptions(rows)))

    def test_scoped_review_requires_unchanged_source_and_destination(self):
        from scopes import candidate

        src, dst = ("17", "cn"), ("11", "pt")
        hashes = {src: "one", dst: "two"}
        item = dict(
            id="17",
            lang="cn",
            candidate="11",
            candidate_lang="pt",
            target="4",
            position="12",
            relation="parallel",
            source_sha256="one",
            candidate_sha256="two",
        )
        main = {dst: [("A", "4", 12), ("X", "1", 14), ("A", "4", 17)]}
        assert candidate(item, hashes, {}, main)
        for key in (src, dst):
            assert not candidate(item, {**hashes, key: "changed"}, {}, main)
        assert not candidate(item, hashes, {}, {dst: [("A", "4", 11), ("A", "4", 12)]})
        assert not candidate(dict(item, position="17"), hashes, {}, main)
        annex = dict(item, position="17", relation="annex")
        assert candidate(annex, hashes, {}, main)
        assert not candidate(annex, hashes, {}, {dst: [("A", "4", 17)]})
        note = dict(item, relation="repeal")
        assert not candidate(note, hashes, {}, main)
        assert candidate(note, hashes, {}, {dst: [("R", "3..5", 12)]})
        assert not candidate(note, hashes, {}, {dst: [("R", "5..7", 12)]})
        scan = dict(item, position="-", relation="volume", page="2", printed_page="45")
        assert not candidate(scan, hashes, {}, main)
        assert candidate(scan, hashes, {dst: "two"}, main)
        assert not candidate(scan, hashes, {dst: "other"}, main)
        assert not candidate(dict(scan, page="0"), hashes, {dst: "two"}, main)
        point = dict(item, relation="point")
        assert not candidate(point, hashes, {}, main)
        assert candidate(
            dict(point, candidate="17", candidate_lang="cn", candidate_sha256="one"),
            hashes,
            {},
            main,
        )

    def test_article_destinations(self):
        from addresses import addresses, article_index

        nodes = [
            ("A", "1", 0, 2),
            ("A", "2", 0, 4),
            ("A", "2", 0, 6),
            ("R", "4..6", 0, 7),
            ("X", "1", 0, 8),
            ("A", "1", 5, 9),
            ("A", "3", 5, 10),
        ]
        local = article_index(nodes)
        references = [
            (1, "1", "self"),
            (2, "2", "self"),
            (3, "3", "self"),
            (4, "9", "quoted"),
            (5, "5", "self"),
        ]
        resolved = list(
            addresses("42", "cn", references, [(9, "BL", "46")], local, {"46": [129]})
        )
        self.assertEqual(
            [row[5:] for row in resolved],
            [
                ("42", [2], "uncertain"),
                ("42", [4, 6], "ambiguous"),
                ("42", [], "outside"),
                ("42", [7], "uncertain"),
                ("BL", [129], "uncertain"),
            ],
        )
        if os.environ.get("TEST_LEAN"):
            header = "42\tcn\tstored\t21\t" + "c" * 64
            tree = (
                header
                + "\t"
                + "\t".join(":".join(map(str, row)) for row in nodes)
                + "\n"
            )
            tree += header.replace("42", "BL") + "\tA:46:0:129\n"

            def send(row):
                return "\t".join(map(str, row)) + "\n"

            stream = (
                tree + "--references\n" + "".join(send(row[:5]) for row in resolved)
            )
            expected = "".join(
                send([*r[:6], ",".join(map(str, r[6])) or "-", r[7]]) for r in resolved
            )
            got = subprocess.check_output(
                [".lake/build/bin/mocheck", "--addresses"], input=stream, text=True
            )
            self.assertEqual(got, expected)

    @unittest.skipUnless(os.environ.get("TEST_LEAN"), "requires built Lean")
    def test_reject_invalid_provisions(self):
        header = "42\tcn\tstored\t21\t" + "c" * 64
        valid = header + "\tA:1:0:1\tP:1:1:2\n"

        def check(lines):
            return subprocess.run(
                [".lake/build/bin/mocheck"], text=True, input=lines, capture_output=True
            )

        self.assertEqual(check(valid).stdout.strip(), "1 1 2")
        self.assertEqual(check(header + "\tR:3..6:0:1\n").stdout.strip(), "1 1 1")
        for malformed in [
            header + "\tR:6..3:0:1\n",
            header + "\tR:0..3:0:1\n",
            header + "\tR:6..6:0:1\n",
            header + "\tR:3..6:0:1\tP:1:1:2\n",
            header + "\tA:3..6:0:1\n",
            valid + valid,
            valid.rstrip() + "\tA:2:0:3\tP:2:1:4\n",
            valid.replace("P:1:1:2", "P:1:0:2"),
            valid.replace("P:1:1:2", "P:1:2:2"),
            valid.replace("P:1:1:2", "P:1:1:1"),
            valid.replace("P:1:1:2", "C:1:1:2"),
            valid.replace("stored", "unlinked"),
            valid.replace("c" * 64, "d" * 63),
        ]:
            self.assertNotEqual(check(malformed).returncode, 0, malformed)
