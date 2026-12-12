"""Optional smoke test with Playwright and installed Chrome, no web server."""

from pathlib import Path

from playwright.sync_api import sync_playwright

with sync_playwright() as api:
    browser = api.chromium.launch(channel="chrome", headless=True)
    for width in (1360, 390):
        p = browser.new_page(viewport={"width": width, "height": 900}, offline=True)
        p.set_default_timeout(20000)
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
        p.fill("#search input", "第7/2025號法律")
        p.press("#search input", "Enter")
        p.wait_for_selector('a[href="#law/45888"]')
        p.locator('a[href="#law/45888"]').first.click()
        p.wait_for_selector("#doc-cn .scroller")
        shot("law")
        p.locator('#doc-cn a[href="#basic/71"]').first.click()
        p.wait_for_selector("#article")
        p.select_option("#article", "a46")
        p.wait_for_selector("[data-rule] .good")
        p.locator("[data-rule] input").first.uncheck()
        assert not p.locator("[data-rule] .good").count()
        shot("basic")
        p.click('nav a[href="#lab"]')
        p.wait_for_selector("#votes")
        assert p.locator("#votes .good").count() == 1
        p.fill("#votes [name=present]", "22")
        p.fill("#votes [name=yes]", "22")
        assert p.locator("#votes .good").count() == 3
        p.click("#lang")
        assert p.locator("html").get_attribute("lang") == "pt"
        shot("lab")
        p.click('nav a[href="#research"]')
        p.wait_for_selector("#leads a")
        shot("research")
        assert not errors, errors
        p.close()
    browser.close()
