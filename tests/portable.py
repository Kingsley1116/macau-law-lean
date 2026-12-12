"""Open a copy of the published reader with no raw files, local chunks or server."""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright


def run(engine="chrome"):
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "results/release.json").read_text())
    if not manifest.get("readings"):
        raise ValueError("Publish the study readings first")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        site = wd / "site"
        shutil.copytree(
            root / "site", site, ignore=shutil.ignore_patterns("local", "*.part")
        )
        assert not (site / "local").exists()
        for name in [
            "results/release.json",
            "results/trees.tsv.gz",
            "data/editions.tsv.gz",
            "results/listing.tsv.gz",
        ]:
            (wd / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(root / name, wd / name)
        args = [
            sys.executable,
            str(root / "scripts/lookup.py"),
            "20250",
            "--article",
            "4",
            "--text",
        ]
        out = subprocess.check_output(args, cwd=wd, text=True)
        assert "第二條第二款" in out and "artigo 3.º" in out.lower()
        url = (site / "index.html").as_uri()
        with sync_playwright() as api:
            if engine == "chrome":
                browser = api.chromium.launch(channel="chrome", headless=True)
            else:
                browser = getattr(api, engine).launch(headless=True)
            page = browser.new_page(
                offline=engine != "webkit", viewport={"width": 390, "height": 850}
            )
            # WebKit's simulated offline mode blocks even the initial file: URL.
            if engine == "webkit":
                page.route(re.compile(r"^https?:"), lambda route: route.abort())
            errors = []
            requests = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda req: requests.append(req.url))
            page.set_default_timeout(35000)
            page.goto(url + "#home?format=reading")
            page.wait_for_selector("#matches a")
            assert (
                f"{manifest['stats']['reading_records']:,}"
                in page.locator("#count").inner_text()
            )
            page.goto(url + "#home?format=reading&text=1&q=公共實體的合作")
            page.wait_for_selector('a[href="#law/45888"]')
            assert not [u for u in requests if "/local/" in u]
            page.locator('a[href="#law/45888"]').first.click()
            page.wait_for_selector("#doc-cn .scroller")
            assert "離線選讀" in page.locator("#reading-mode").inner_text()
            assert not page.locator(".localPdf").count()
            page.goto(url + "#research/coverage?year=1872")
            page.wait_for_selector("#coverage-year")
            assert page.input_value("#coverage-year") == "1872"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.locator(".coverage-total").click()
            page.wait_for_selector("#matches a")
            assert page.input_value("#year") == "1872"
            page.goto(url + "#home?format=scans&q=724")
            result = page.locator('a[href="#law/print-0ebd1e60636b9166"]')
            result.wait_for()
            assert "原刊第 724 頁" in result.inner_text()
            result.click()
            page.wait_for_selector('.volume a[href$="bo-ii-8-97.pdf#page=12"]')
            assert page.locator(".volume a").filter(has_text="724").count() == 2
            assert not page.locator(".localPdf").count()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.goto(url + "#law/12715")
            page.wait_for_selector("#doc-cn .scroller")
            page.wait_for_selector("#doc-pt .scroller")
            assert page.locator(".issue-scan").count() == 2
            for n in (15, 20):
                assert (
                    page.locator(f'.volume a[href$="bo-i-31-94.pdf#page={n}"]').count()
                    == 1
                )
            assert not page.locator(".localPdf").count()
            page.goto(url + "#law/3574?lang=pt&pos=1")
            page.locator("#doc-pt .highlight").filter(has_text="58/78").wait_for()
            page.locator(".issue-scan").filter(has_text="55/78").wait_for()
            page.goto(url + "#law/2390?article=20")
            page.locator("#doc-cn .highlight").filter(has_text="第二十條").wait_for()
            page.locator('.voters a[href$="?article=33"]').click()
            page.locator("#doc-pt .highlight").filter(has_text="Artigo 33.º").wait_for()
            assert page.locator(".voters [data-form] a").count() == 2
            assert not page.locator(".localPdf").count()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.goto(url + "#law/18364")
            page.wait_for_selector("#doc-pt .scroller")
            assert not page.locator(".localPdf").count()
            assert page.locator('.shared a[href$="#page=40"]').count() == 1
            assert page.locator('.shared a[href$="#page=41"]').count() == 1
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.locator('.shared a[href="#law/18319"]').first.click()
            page.locator(".publication-index summary").click()
            assert page.locator(".publication-index li").count() == 28
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.goto(url + "#law/20250?article=4")
            page.locator("#doc-cn .highlight").filter(has_text="第四條").wait_for()
            assert "Artigo 4.º" in page.locator("#doc-pt .highlight").inner_text()
            page.goto(url + "#law/45420?item=5")
            page.locator("#doc-pt .highlight").filter(
                has_text="1/94/M, de 1"
            ).wait_for()
            assert "一月三日" in page.locator("#doc-cn .highlight").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.goto(url + "#law/17551?article=986")
            page.locator("#doc-pt .highlight").filter(has_text="986").wait_for()
            page.goto(url + "#home?text=1&q=公共實體的合作")
            page.locator("#count a").click()
            page.wait_for_selector('a[href="#law/45888"]')
            assert page.input_value("#format") == "reading"
            assert not errors, errors
            # Reload while the language switch is decoding a new copy of the text.
            page.goto(url + "#law/3574?lang=pt&pos=1")
            page.wait_for_selector("#doc-pt .highlight")
            page.click("#lang")
            page.wait_for_selector('html[lang="pt"]')
            page.click("#lang")
            # A stale local file must not be silently replaced by a good reading.
            code = page.evaluate('byID.get("20250")[3]')
            folder = site / "local"
            folder.mkdir()
            (folder / f"{code}.js").write_text(f'window.receive({code},"invalid");\n')
            page.goto(url + "#law/20250")
            page.reload()
            page.locator("#reading-mode").filter(has_text="核對失敗").wait_for()
            assert not page.locator("#doc-cn .scroller").count()
            assert not errors, errors
            assert all(u.startswith("file:") for u in requests)
            browser.close()
            (folder / f"{code}.js").unlink()
        with (site / "readings.js").open("a") as f:
            f.write(" ")
        p = subprocess.run(args, cwd=wd, capture_output=True, check=False)
        assert (
            p.returncode != 0 and b"checksum mismatch: site/readings.js" in p.stderr
        ), p.stderr
        print(
            "Standalone reader, selected-text search, CLI and checksum failures checked."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--engine", choices=("chrome", "firefox", "webkit"), default="chrome"
    )
    run(parser.parse_args().engine)
