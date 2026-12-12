"""Optional smoke test with Playwright and installed Chrome, no web server."""

import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

with sync_playwright() as api:
    browser = api.chromium.launch(channel="chrome", headless=True)
    for width in (1360, 390):
        p = browser.new_page(viewport={"width": width, "height": 900}, offline=True)
        p.set_default_timeout(45000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "console",
            lambda msg: print(msg.text[:200]) if msg.type == "error" else None,
        )
        p.goto((Path("site/index.html").resolve()).as_uri())
        p.wait_for_selector("#matches a")

        def shot(name):
            p.screenshot(path=f".cache/{name}{width}.png")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), name

        shot("home")
        p.click("#next")
        p.wait_for_selector("#prev:enabled")
        p.click("#prev")
        p.wait_for_selector("#prev:disabled")
        p.select_option("#format", "extract")
        p.wait_for_selector('a[href="#law/18463"]')
        assert p.locator("#matches a").count() == 5
        assert "批示摘錄" in p.locator(".meta").first.inner_text()
        p.select_option("#format", "parallel")
        p.wait_for_selector(
            '#format option[value="parallel"][selected]', state="attached"
        )
        p.select_option("#year", "2025")
        p.wait_for_selector('#year option[value="2025"][selected]', state="attached")
        p.select_option("#type", "law")
        p.wait_for_selector('#type option[value="law"][selected]', state="attached")
        p.check("#full")
        p.wait_for_selector("#full[checked]")
        p.fill("#search input", "公共實體的合作")
        p.press("#search input", "Enter")
        p.wait_for_selector('#search input[value="公共實體的合作"]')
        p.wait_for_selector('a[href="#law/45888"]')
        assert "2025" in p.locator(".meta").first.inner_text()
        p.locator('a[href="#law/45888"]').first.click()
        p.wait_for_selector("#doc-pt .scroller")
        p.click(".crumb")
        p.wait_for_selector('a[href="#law/45888"]')
        assert p.input_value("#year") == "2025" and p.input_value("#type") == "law"
        assert p.is_checked("#full")
        assert p.input_value("#format") == "parallel"
        p.uncheck("#full")
        p.wait_for_selector("#full:not([checked])")
        p.wait_for_selector("#matches .notice")
        p.fill("#search input", "第7/2025號法律")
        p.press("#search input", "Enter")
        p.wait_for_selector('a[href="#law/45888"]')
        p.locator('a[href="#law/45888"]').first.click()
        p.wait_for_selector("#doc-cn .scroller")
        shot("law")
        pdf = p.locator("article .localPdf").first.evaluate("(a) => a.href")
        file = Path(unquote(urlsplit(pdf).path))
        assert file.suffix == ".pdf"
        with file.open("rb") as f:
            assert f.read(4) == b"%PDF"
        p.locator('#doc-cn a[href="#basic/71"]').first.click()
        p.wait_for_selector("#article")
        p.select_option("#article", "a46")
        p.wait_for_selector("[data-rule] .good")
        p.locator("[data-rule] input").first.uncheck()
        assert not p.locator("[data-rule] .good").count()
        shot("basic")
        p.select_option("#article", "c10")
        p.wait_for_selector(".note")
        assert not p.locator("[data-rule]").count()
        assert "400" in p.locator(".paper").last.inner_text()
        p.click('nav a[href="#lab"]')
        p.wait_for_selector("#votes")
        assert p.locator("#votes .good").count() == 1
        p.fill("#votes [name=present]", "22")
        p.fill("#votes [name=yes]", "22")
        assert p.locator("#votes .good").count() == 3
        p.fill("#votes [name=yes]", "23")
        assert p.locator("#votes .note").count() == 1
        p.fill("#votes [name=yes]", "22")
        p.click("#lang")
        assert p.locator("html").get_attribute("lang") == "pt"
        shot("lab")
        p.locator("#wage").scroll_into_view_if_needed()
        assert p.locator('#wage-result [data-result="three"]').count() == 1
        assert "Conclusão oposta" in p.locator("#wage-result").inner_text()
        p.click("#example-b")
        assert p.locator('#wage-result [data-result="below"]').count() == 1
        assert "Conclusão oposta" in p.locator("#wage-result").inner_text()
        p.select_option("#wage select", "202602")
        assert p.locator('#wage-result [data-result="review"]').count() == 1
        p.fill('#wage [name="hours2"]', "0")
        assert p.locator("#wage-result .note").count() == 1
        p.click("#example-a")
        p.locator("#wage-result").scroll_into_view_if_needed()
        shot("wage")
        p.click('nav a[href="#research"]')
        p.wait_for_selector("#leads a")
        shot("research")
        p.locator('a[href="#research/coverage"]').first.click()
        p.wait_for_selector("#coverage-year")
        assert p.evaluate("""() => {
          const counted = {};
          for (const row of catalogue) {
            if (row[0] === "BL") continue;
            const table = counted[row.year] ??= {};
            table[row.format] = (table[row.format] || 0) + 1;
          }
          return Object.keys(counted).length === Object.keys(RELEASE.coverage).length &&
            Object.entries(RELEASE.coverage).every(([year,group]) =>
              ["parallel","web","pdf","volume","listing","empty","extract"].every(
                kind => group[kind] === (counted[year]?.[kind] || 0)));
        }""")
        shot("coverage")
        p.select_option("#coverage-year", "1999")
        p.wait_for_selector(
            '.coverage-list a[href*="year=1999"][data-format="parallel"]'
        )
        shown = p.locator(
            '.coverage-list a[data-format="parallel"] strong'
        ).inner_text()
        p.locator('.coverage-list a[data-format="parallel"]').click()
        p.wait_for_selector("#matches a")
        assert p.input_value("#year") == "1999"
        assert (
            p.input_value("#format") == "parallel"
            and shown in p.locator("#count").inner_text()
        )
        p.click('nav a[href="#research"]')
        p.wait_for_selector("#leads a")
        p.select_option("#filter", "historical")
        p.wait_for_selector(
            '#filter option[value="historical"][selected]', state="attached"
        )
        assert p.locator("#leads a").count() == 20
        p.locator("#reviewPager a").last.click()
        p.locator("#reviewPager").filter(has_text="2 / ").wait_for()
        p.locator('a[href="#law/28258"]').first.click()
        p.wait_for_selector(".findings[open]")
        assert p.locator('.findings a[href="#basic/64"]').count()
        assert p.locator('.findings a[href="#basic/65"]').count()
        shot("links")
        p.click('nav a[href="#research"]')
        p.locator('a[href="#lab/wage"]').click()
        p.wait_for_selector('#wage-result [data-result="three"]')
        assert p.evaluate(
            'document.querySelector("#wage").getBoundingClientRect().top < innerHeight'
        )
        p.goto(Path("site/index.html").resolve().as_uri() + "#law/31840")
        for lang, article in [("cn", "第十四條"), ("pt", "Artigo 14.º")]:
            pane = p.locator("#doc-" + lang)
            target = (
                pane.locator(f'a[href^="#law/31840?lang={lang}&pos="]')
                .filter(has_text="14")
                .first
            )
            target.click()
            pane.locator(".highlight").filter(has_text=article).wait_for()
        p.goto(Path("site/index.html").resolve().as_uri() + "#law/34815")
        p.wait_for_selector(".payments[open] .distinct")
        assert p.locator(".payments tbody tr").count() == 9
        assert p.locator(".payments .distinct td").all_text_contents() == [
            "432 233,30",
            "433 233,30",
        ]
        assert p.locator(".payments tfoot tr:last-child td").all_text_contents() == [
            "0,00",
            "1 000,00",
        ]
        p.locator(".payments summary").scroll_into_view_if_needed()
        shot("instalments")
        p.locator(".payments .distinct a").last.click()
        p.locator("#doc-pt .highlight").filter(has_text="433 233,30").wait_for()
        p.goto(Path("site/index.html").resolve().as_uri() + "#law/20250")
        p.wait_for_selector(".comparison .triad")
        assert p.locator(".triad strong").all_text_contents() == [
            "2 (2)",
            "3 (2)",
            "3 (2)",
            "4",
            "6",
            "6",
        ]
        assert p.locator(".comparison a[href*='avce-2-2002.pdf']").count() == 7
        p.wait_for_selector("#parallel input:checked")
        shot("agreement")
        p.locator('.triad > a[href$="article=4"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 4.º").wait_for()
        assert "第四條" in p.locator("#doc-cn .highlight").inner_text()
        p.locator('.findings a[href$="article=12"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 12.º").wait_for()
        assert "第十二條" in p.locator("#doc-cn .highlight").inner_text()
        p.goto(Path("site/index.html").resolve().as_uri() + "#law/47241")
        p.wait_for_selector("#parallel input:checked")
        assert p.locator("#doc-pt select option").count() == 313
        p.select_option("#doc-cn select", index=312)
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 312.º").wait_for()
        p.uncheck("#parallel input")
        p.select_option("#doc-pt select", index=1)
        assert "第三百一十二條" in p.locator("#doc-cn .highlight").inner_text()
        assert "Artigo 1.º" in p.locator("#doc-pt .highlight").inner_text()
        url = Path("site/index.html").resolve().as_uri()
        p.goto(url + "#law/18194")
        p.wait_for_selector("#parallel input:checked")
        assert p.locator("#doc-pt select option").count() == 188
        p.select_option("#doc-pt select", index=187)
        p.locator("#doc-cn .highlight").filter(has_text="第一百八十七條").wait_for()
        p.goto(url + "#law/print-84a2fa5c91b74e1f")
        p.wait_for_selector(".volume .localPdf")
        assert p.locator('a[href$="bo-ii-50-sup4-99.pdf"]').count() == 2
        assert (
            "A página do diploma não foi verificada"
            in p.locator("#doc-pt").inner_text()
        )
        assert not p.locator("article .scroller").count()
        volumes = p.locator(".volume .localPdf").evaluate_all(
            "(all) => all.map(a => a.href)"
        )
        assert len(volumes) == 2 and volumes[0] == volumes[1]
        with Path(unquote(urlsplit(volumes[0]).path)).open("rb") as f:
            assert f.read(4) == b"%PDF"
        shot("volume")
        p.goto(url + "#home?format=scans&q=4208")
        p.locator('a[href="#law/print-4d2d05576f184efc"]').click()
        p.wait_for_selector('.group .localPdf[href$="#page=3"]')
        assert p.locator('.group a[href$="pt-126-88-cn.pdf#page=3"]').count() == 1
        assert p.locator('.group .localPdf[href$="#page=1"]').count() == 1
        assert p.locator(".scan-note").filter(has_text="4208").count() == 2
        p.goto(url + "#law/print-e7cfc393a760a05e")
        p.locator(".scan-note").filter(has_text="suplemento").first.wait_for()
        p.goto(url + "#law/print-8f5ce124dceadfa1")
        p.wait_for_selector('.scan-note a[href$="sactc-14-99.pdf#page=1"]')
        assert p.locator('.scan-note a[href$="sactc-15-99.pdf#page=1"]').count() == 1
        assert p.locator('.group a[href*="sactc-14-99.pdf"]').count() == 0
        p.goto(url + "#law/print-2b3ff730977e6b0a")
        p.wait_for_selector('.volume .localPdf[href$="#page=9"]')
        assert p.locator('.volume a[href$="bo-ii-48-97.pdf#page=9"]').count() == 2
        assert p.locator(".scan-note").filter(has_text="147/SATOP/97").count() == 2
        assert "148/SATOP/97" in p.locator("#doc-pt").inner_text()
        shot("print-scan")
        p.goto(url + "#law/20126")
        p.locator(".comparison").filter(has_text="2364").wait_for()
        p.wait_for_selector("#doc-pt .scroller")
        assert p.locator('article a[href*="/ii/2001/52/"][href$="#75"]').count() == 2
        assert p.locator('article a[href*="/i/2001/52/"][href$="#75"]').count() == 2
        p.goto(url + "#law/18364")
        p.wait_for_selector('.shared .localPdf[href$="#page=41"]')
        assert p.locator('.shared a[href="#law/18319"]').count() == 2
        for page in (40, 41):
            assert p.locator(f'.shared a[href$=".pdf#page={page}"]').count() == 2
        assert p.locator('article a[href$=".asp#A5"]').count() == 2
        assert p.locator('article a[href$=".asp#5"]').count() == 2
        assert "十人" in p.locator("#doc-cn").inner_text()
        assert "Dez membros" in p.locator("#doc-pt").inner_text()
        shot("decision")
        p.locator('.shared a[href="#law/18319"]').first.click()
        p.locator(".publication-index summary").click()
        assert p.locator(".publication-index li").count() == 28
        p.locator('.publication-index a[href="#law/18362"]').click()
        p.wait_for_url(url + "#law/18362")
        p.wait_for_selector('article .group a[href$=".asp#4"]')
        p.locator("#doc-cn .scroller").filter(has_text="司法機關產生辦法").wait_for()
        assert "基本法委員會" not in p.locator("#doc-cn .scroller").inner_text()
        p.goto(url + "#law/13219")
        p.wait_for_selector('.shared .localPdf[href$="#page=2"]')
        assert p.locator(".shared").count() == 1
        assert "8-D194" in p.locator("#doc-pt").inner_text()
        assert (
            p.locator('.comparison a[href*="files.dre.pt/"][href$="#page=8"]').count()
            == 1
        )
        assert not p.locator("#doc-cn .scroller").count()
        p.locator('.comparison a[href="#law/13216"]').click()
        p.wait_for_selector('.shared .localPdf[href$="#page=8"]')
        assert "15-2-94" in p.locator("#doc-pt").inner_text()
        p.goto(url + "#law/28713")
        p.wait_for_selector(".volume .localPdf")
        assert not p.locator("article .scroller").count()
        assert p.locator(".comparison a[href$='#page=1']").count() == 2
        p.locator('.comparison a[href="#law/10253"]').click()
        p.wait_for_selector("#doc-pt .scroller")
        p.goto(url + "#law/18463")
        p.wait_for_selector(".volume .localPdf")
        assert p.locator('.volume a[href$=".pdf#page=3"]').count() == 4
        assert "cinco despachos" in p.locator("#doc-pt").inner_text()
        assert not p.locator("article .scroller").count()
        shot("extract")
        p.goto(url + "#law/17210?article=1335")
        p.locator("#doc-pt .highlight").filter(
            has_text="Artigo 1330.º a Artigo 1336.º"
        ).wait_for()
        assert "三十六條" in p.locator("#doc-cn .highlight").inner_text()
        assert "3 notas de revogação" in p.locator("#parallel").inner_text()
        dates = p.locator(".approval-date").all_inner_texts()
        assert len(dates) == 2 and all("1999-08-03" in x for x in dates)
        shot("civil")
        p.locator('.comparison a[href="#law/17210?article=1337"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 1337.º").wait_for()
        p.locator('.comparison a[href="#law/38949?article=72"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 72.º").wait_for()
        p.goto(url + "#law/17551?article=652-C")
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 652.º-C").wait_for()
        assert "條 - C" in p.locator("#doc-cn .highlight").inner_text()
        assert p.locator('.adopting a[href="#law/17571"]').count() == 2
        for page in (145, 354):
            assert p.locator(f'.adopting .localPdf[href$="#page={page}"]').count() == 1
        for number in (982, 981, 986):
            p.locator(f'.comparison a[href$="article={number}"]').click()
            p.locator("#doc-pt .highlight").filter(
                has_text=f"Artigo {number}.º"
            ).wait_for()
        p.locator(".comparison").scroll_into_view_if_needed()
        shot("procedure")

        p.goto(url + "#law/17332")
        p.wait_for_selector("#parallel input:checked")
        assert p.locator("#doc-pt select option").count() == 90
        shot("paths")
        for route, cn, pt, pages in [
            (
                "passage=reference",
                "第11條和附則4",
                "número 11 do Apêndice 4.º",
                (78, 6),
            ),
            ("article=11", "11.（1）", "11. (1)", (79, 7)),
            (
                "passage=appendix",
                "11. 澳門民用航空局在重新認可",
                "11. Serão tidos em conta",
                (98, 26),
            ),
            ("article=73", "7.3（1）", "73. (1)", (91, 20)),
        ]:
            p.locator(f'.comparison a[href="#law/17332?{route}"]').click()
            for language, s, page in zip(("cn", "pt"), (cn, pt), pages):
                p.locator(f"#doc-{language} .highlight").filter(has_text=s).wait_for()
                assert p.locator(f'.localPdf[href$="#page={page}"]').count() == 1
        assert (
            p.locator("#doc-cn select option:checked").inner_text().startswith("73 · ")
        )
        p.goto(url + "#research/periods")
        p.wait_for_selector("#period-list a")
        counts = p.locator(".period-groups strong").all_text_contents()
        assert counts == ["12", "316", "4"], counts
        assert p.locator("#period-list a").count() == 12
        shot("periods")
        p.locator('#period-list a[href="#law/47204"]').click()
        p.wait_for_selector(".check-period")
        p.locator(".check-period").click()
        p.wait_for_selector("#periodForm")
        p.locator('.period-groups a[href*="range=after"]').click()
        p.wait_for_selector('#period-list a[href="#law/44335"]')
        assert p.locator("#period-list a").count() == 4
        p.fill("#day", "2025-08-24")
        p.click("#periodForm button")
        p.wait_for_selector('.period-groups a[href*="day=2025-08-24"]')
        assert not p.locator('#period-list a[href="#law/44335"]').count()
        p.locator('.period-groups a[href*="range=inside"]').click()
        p.wait_for_selector(".pager a")
        assert p.locator("#period-list a").count() == 20
        p.goto(url + "#research/periods?day=2025-02-29")
        p.wait_for_selector('#day[value="2026-12-12"]')
        p.goto(url + "#research?kind=ambiguous")
        p.locator('#leads a[href^="#law/19401?lang=cn"]').first.click()
        p.wait_for_selector(".scope-links")
        assert "Vários destinos" in p.locator(".findings").inner_text()
        for pos in (54, 15):
            p.locator(
                f'.scope-links a[href="#law/19401?lang=cn&pos={pos}"]'
            ).first.click()
            p.locator("#doc-cn .highlight").filter(has_text="第四條").wait_for()
            assert p.locator("#doc-cn .highlight").count() == 1
        p.goto(url + "#law/6137?article=10")
        p.locator("#doc-cn .highlight").filter(has_text="第一○條").wait_for()
        p.goto(url + "#law/2390?article=20")
        p.locator("#doc-cn .highlight").filter(has_text="第二十條").wait_for()
        assert p.locator('a.localPdf[href$="#page=3"]').count() == 2
        for page in (22, 23):
            assert p.locator(f'.voters a[href$="#page={page}"]').count() == 2
        for n, title in [(33, "第三十三條"), (34, "第三十四條")]:
            p.locator(f'.voters a[href$="?article={n}"]').click()
            p.locator("#doc-cn .highlight").filter(has_text=title).wait_for()
            p.locator("#doc-pt .highlight").filter(has_text=f"Artigo {n}.º").wait_for()
            assert p.locator('a.localPdf[href$="#page=5"]').count() == 2
        p.locator(".voters").scroll_into_view_if_needed()
        shot("voters")
        if not json.loads(Path("results/release.json").read_text())["partial"]:
            for doc, cn, por in [("12715", 20, 15), ("9796", 13, 11)]:
                p.goto(url + "#law/" + doc)
                p.wait_for_selector(".issue-scan")
                assert p.locator(".issue-scan").count() == 2
                p.wait_for_selector(f'.volume a.localPdf[href$="#page={cn}"]')
                p.wait_for_selector(f'.volume a.localPdf[href$="#page={por}"]')
                assert p.locator(".volume").count() == 2
                assert len(p.locator("#doc-cn").inner_text()) > 300
                assert len(p.locator("#doc-pt").inner_text()) > 300
            p.goto(url + "#law/3574?lang=pt&pos=1")
            p.locator("#doc-pt .highlight").filter(
                has_text="Decreto n.º 58/78"
            ).wait_for()
            p.locator(".issue-scan").filter(has_text="55/78").wait_for()
            p.wait_for_selector('.volume a.localPdf[href$="#page=3"]')
            p.locator(".collision").scroll_into_view_if_needed()
            shot("collision")
            p.locator('.collision a[href="#law/10652"]').click()
            p.locator("article p").filter(has_text="55/78").first.wait_for()
            p.goto(url + "#law/13070")
            p.locator(".translated-order").filter(has_text="384").wait_for()
            p.goto(url + "#law/10402")
            p.locator('.running-head a[href="#law/10409"]').click()
            p.wait_for_selector('.running-head a[href$="#page=2"]')
            p.goto(url + "#law/1908")
            p.locator(".ordinances").filter(has_text="22 323").wait_for()
            p.locator("#doc-pt").filter(has_text="268, de 18-11-1966").wait_for()
            p.locator('.ordinances a[href="#law/1665"]').click()
            p.locator("#doc-pt").filter(has_text="Portaria n.º 19004").wait_for()
            p.goto(url + "#law/485")
            p.locator(".maritime").filter(has_text="473").wait_for()
            p.locator('.maritime a[href*="law/495?"]').click()
            p.locator("#doc-pt .highlight").filter(has_text="abalroação").wait_for()
            p.locator('.maritime a[href*="law/494?"]').click()
            p.locator("#doc-pt .highlight").filter(
                has_text="assistência e de salvação"
            ).wait_for()
            p.goto(url + "#law/45918")
            p.locator(".portaria").filter(has_text="1499").wait_for()
            assert p.locator('.portaria a[href*="14601460.pdf"]').count() == 1
            assert not p.locator(".localPdf").count()
        p.goto(url + "#law/3220?lang=cn&pos=31")
        p.locator("#doc-cn .highlight").filter(has_text="本法令第五條").wait_for()
        p.locator('.accounts a[href$="cn&pos=14"]').click()
        p.locator("#doc-cn .highlight").filter(has_text="銷五條").wait_for()
        assert p.locator('a.localPdf[href$="#page=2"]').count() == 2
        p.locator('.accounts a[href$="pt&pos=14"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Art. 5.º").wait_for()
        p.locator('.accounts a[href$="pt&pos=56"]').click()
        p.locator("#doc-pt .highlight").filter(
            has_text="Comissão de Inscrição"
        ).wait_for()
        assert p.locator('a.localPdf[href$="#page=3"]').count() == 2
        p.goto(url + "#law/3455?lang=pt&pos=6")
        p.locator("#doc-pt .highlight").filter(has_text="143.º").wait_for()
        assert p.locator(".teaching li").count() == 4
        p.locator('.teaching a[href^="#law/2854?"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="duas vias").wait_for()
        assert p.locator('.teaching [aria-current] a[href$="#page=8"]').count() == 1
        p.wait_for_selector('.localPdf[href$="#page=8"]')
        p.locator(".teaching").scroll_into_view_if_needed()
        shot("teaching")
        p.locator('.teaching a[href^="#law/4499?"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="ad hoc").wait_for()
        assert p.locator('.teaching [aria-current] a[href$="#page=1"]').count() == 1
        p.goto(url + "#law/24098")
        p.wait_for_selector(".scope-links")
        p.locator(".findings").scroll_into_view_if_needed()
        assert "Revogado" in p.locator("main").inner_text()
        assert "廢止" in p.locator("main").inner_text()
        shot("scopes")
        p.locator('.scope-links a[href="#law/22423?lang=cn&pos=20"]').click()
        p.locator("#doc-cn .highlight").filter(has_text="第二條").wait_for()
        p.goto(url + "#law/9367")
        p.locator('.scope-links a[href$="?scan=15"]').click()
        p.wait_for_selector('.volume .localPdf[href$="#page=15"]')
        assert p.locator('.volume a[href$="#page=15"]').count() == 4
        assert "3291" in p.locator("#doc-pt").inner_text()
        assert not p.locator("article .scroller").count()
        p.goto(url + "#law/9018")
        p.locator('.scope-links a[href="#law/8477?lang=pt&pos=65"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 10.º").wait_for()
        p.goto(url + "#law/45420?item=5")
        p.locator("#doc-cn .highlight").filter(
            has_text="一月三日第1/94/M號法令"
        ).wait_for()
        p.locator("#doc-pt .highlight").filter(
            has_text="1/94/M, de 1 de Janeiro"
        ).wait_for()
        assert p.locator(".annex-grid strong").all_text_contents() == [
            "1994-01-03",
            "1994-01-01",
            "1994-01-03",
        ]
        assert p.locator("#annex-row option").count() == 37
        assert p.locator('.localPdf[href$="#page=80"]').count() == 2
        assert p.locator('.confirmation a[href$="#page=1"]').count() == 1
        p.locator(".confirmation").scroll_into_view_if_needed()
        shot("annex")
        p.locator('.confirmation a[href="#law/12301"]').click()
        p.wait_for_selector('.localPdf[href$="#page=1"]')
        p.locator('.confirmed-by a[href="#law/45420?item=5"]').click()
        p.wait_for_selector("#annex-row")
        p.select_option("#annex-row", "6")
        p.locator("#doc-pt .highlight").filter(has_text="2/94/M").wait_for()
        assert p.locator('.localPdf[href$="#page=80"]').count() == 0
        p.goto(url + "#law/5770")
        p.locator(".confirmed-by .note").filter(has_text="xxx").wait_for()
        p.locator('.confirmed-by a[href="#law/38946?item=374"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="89/84/M").wait_for()
        assert p.locator('.localPdf[href$="#page=11"]').count() == 2
        assert p.locator("#annex-row option").count() == 473
        p.select_option("#annex-row", "93")
        p.locator("#doc-cn .highlight").filter(
            has_text="三月八日第1/76號法令"
        ).wait_for()
        assert "1/76/M" in p.locator(".annex-grid").inner_text()
        assert p.locator('.confirmation a[href$="/dl-1-76.pdf#page=1"]').count() == 1
        assert p.locator('.localPdf[href$="#page=5"]').count() == 2
        p.locator('.confirmation a[href="#law/38946?article=3"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 3.º").wait_for()
        p.goto(url + "#research?kind=adjacent")
        p.locator('#leads a[href^="#law/41847?"]').click()
        p.locator("#doc-cn .highlight").filter(has_text="第五十四條第四條").wait_for()
        p.locator(".comparison").scroll_into_view_if_needed()
        shot("adjoining")
        p.locator('.comparison a[href="#law/38914?article=54"]').click()
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 54.º").wait_for()
        p.goto(url + "#law/41847")
        p.locator('.comparison a[href="#law/10849"]').click()
        p.wait_for_selector('.localPdf[href$="#page=10"]')
        assert p.locator('.localPdf[href$="#page=6"]').count() == 1
        assert "第二十三條至二十六條" in p.locator(".comparison").inner_text()
        p.goto(url + "#law/20267")
        p.wait_for_selector(".counterpart")
        assert p.locator(".counterpart").count() == 1 and p.locator(
            ".counterpart a"
        ).get_attribute("href").endswith("bo05_cn.asp")
        assert "政府" in p.locator("#doc-cn .scroller").first.inner_text()
        p.goto(url + "#home?format=pdf&q=14122")
        p.locator('a[href="#law/14122"]').click()
        p.wait_for_selector(".pdf-notice")
        assert p.locator(".pdf-notice").count() == 2
        p.wait_for_selector(".localPdf")
        assert (
            p.locator(".localPdf").count() == 2 and not p.locator(".scroller").count()
        )
        p.goto(url + "#law/14668?article=1")
        p.locator("#doc-pt .highlight").filter(has_text="Artigo 1.º").wait_for()
        assert p.locator(".no-version").count() == 1
        assert (
            p.locator("#parallel").is_hidden()
            and not p.locator("#doc-cn .scroller").count()
        )
        p.goto(url + "#home?format=volume&q=cn280-28")
        p.wait_for_selector('a[href="#law/print-84a2fa5c91b74e1f"]')
        assert "Edição ou suplemento" in p.locator(".meta").first.inner_text()
        p.check("#full")
        p.locator("#count").filter(has_text="não têm texto integral").wait_for()
        assert not errors, errors
        p.close()
    browser.close()
