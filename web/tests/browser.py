"""Playwright tests against a running local Workers preview. No third-party requests."""

import argparse
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright


def check(browser, root, width):
    errors, outside = [], []
    page = browser.new_page(
        base_url=root,
        viewport={"width": width, "height": 865},
        reduced_motion="reduce",
    )
    page.set_default_timeout(8000)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on(
        "request",
        lambda req: outside.append(req.url) if not req.url.startswith(root + "/") else None,
    )
    mobile = width <= 760

    def fit():
        page.evaluate("document.fonts.ready")
        overflow = page.evaluate(
            """() => {
              const w = document.documentElement.clientWidth
              const boxes = document.querySelectorAll('.amounts, .pay-inputs, .numbers, .mast, .featured')
              const cut = [...boxes].filter(e => e.scrollWidth > e.clientWidth + 1)
              return [document.documentElement.scrollWidth - w, ...cut.map(e => e.className)]
            }"""
        )
        assert overflow == [0], (width, page.url, overflow)

    def open_page(path):
        response = page.goto(path)
        assert response.ok, (response.status, path)
        expect(page.locator("html")).to_have_class("js")
        fit()

    def activate(link, url):
        page.locator(link).first.click()
        page.wait_for_url("**/" + url)
        expect(page.locator("html")).to_have_class("js")
        fit()

    open_page("/")
    expect(page.locator(".feature")).to_have_count(3)
    expect(page.locator(".numbers dd")).to_have_count(5)
    assert page.locator(".panorama img").evaluate("e=>e.complete && e.naturalWidth>0")
    if mobile:
        expect(page.locator(".navigation")).not_to_be_visible()
        page.press(".hamburger", "Enter")
        expect(page.locator(".navigation")).to_be_visible()
        expect(page.locator(".navigation a").first).to_be_focused()
        page.keyboard.press("Escape")
        expect(page.locator(".navigation")).not_to_be_visible()
        page.click(".hamburger")
        expect(page.locator(".navigation")).to_be_visible()
    activate(".navigation a[href='/findings/']", "findings/")
    expect(page.locator("#studies a:visible")).to_have_count(31)
    page.click('[data-filter="money"]')
    page.fill("#search input", "１,０００")
    expect(page.locator("#studies a[data-index='15']")).to_be_visible()
    assert parse_qs(urlsplit(page.url).query)["category"] == ["money"]
    page.click("[data-language]")
    expect(page.locator("html")).to_have_attribute("lang", "pt")
    expect(page.locator("#search input")).to_have_value("１,０００")
    expect(page.locator('[data-filter="money"]')).to_have_attribute("aria-pressed", "true")
    page.fill("#search input", "zzz-not-found")
    expect(page.locator("#empty")).to_be_visible()
    page.click("[data-clear]")
    expect(page.locator("#studies a:visible")).to_have_count(31)
    page.fill("#search input", "vacinas")
    activate("#studies a[data-index='15']", "pt/findings/thousand-patacas/")
    page.click("#compare")
    expect(page.locator("#comparison")).to_contain_text("parcela 3")
    expect(page.locator(".compared .different")).to_have_count(1)
    activate("[data-language]", "findings/thousand-patacas/")
    page.click("#compare")
    expect(page.locator("#comparison")).to_contain_text("1,000 澳門元")
    page.locator("details.code summary").first.click()
    expect(page.locator(".code pre").first).to_be_visible()
    fit()
    activate('.citations a[href*="lang=cn"]', "sources/34815/?lang=cn&pos=11")
    expect(page.locator(".highlight")).to_contain_text("432,233.30")
    open_page("/findings/hourly-pay/")
    expect(page.locator("#weighted")).to_have_text("35.20")
    expect(page.locator("#simple")).to_have_text("34.67")
    page.click('[data-sample="1"]')
    expect(page.locator("#weighted")).to_have_text("34.50")
    expect(page.locator("#simple")).to_have_text("35.33")
    expect(page.locator("#verdict")).to_contain_text("未達")
    page.fill("#v1", "0")
    expect(page.locator("#averages")).not_to_be_visible()
    page.fill("#v1", "80")
    page.fill("#v4", "5600")
    expect(page.locator("#verdict")).to_contain_text("7 月本身")
    for i, value in enumerate([3500, 100, 3500, 100, 3499, 100]):
        page.fill(f"#v{i}", str(value))
    expect(page.locator("#weighted")).to_have_text("< 35.00")
    expect(page.locator("#verdict")).to_contain_text("未達")
    page.click('[data-sample="0"]')
    expect(page.locator("#weighted")).to_have_text("35.20")
    open_page("/findings/nominations/")
    page.press("#groups", "End")
    expect(page.locator(".short")).to_have_count(2)
    expect(page.locator(".short p").last).to_contain_text("62 人")
    page.press("#groups", "Home")
    expect(page.locator(".short")).to_have_count(0)
    expect(page.locator(".range-label output")).to_have_text("1")
    activate('.citations a[href*="/an1/"]', "basic-law/an1/")
    page.click("[data-view=pt]")
    expect(page.locator("[data-side=cn]")).not_to_be_visible()
    page.click("[data-view=both]")
    expect(page.locator("[data-side=cn]")).to_be_visible()
    page.select_option("#basic-jump", "/basic-law/46/")
    page.wait_for_url("**/basic-law/46/")
    activate(".prev-next [rel=next]", "basic-law/47/")
    activate(".prev-next [rel=prev]", "basic-law/46/")
    activate(".inner-head .back", "basic-law/")
    expect(page.locator("[data-entry]:visible")).to_have_count(151)
    page.fill("#directory input", "宗教信仰")
    assert 0 < page.locator("[data-entry]:visible").count() < 151
    page.fill("#directory input", "religiao")
    assert 0 < page.locator("[data-entry]:visible").count() < 151
    open_page("/sources/")
    expect(page.locator("[data-entry]:visible")).to_have_count(144)
    page.fill("#directory input", "17551")
    expect(page.locator("[data-entry]:visible")).to_have_count(1)
    open_page("/findings/debts-or-evidence/")
    activate('.citations a[href*="article=986"]', "sources/17551/?article=986")
    expect(page.locator(".scroller .highlight")).to_have_count(2)
    expect(page.locator("[data-side=cn] .highlight")).to_have_text("第九百八十六條")
    page.click("[data-language]")
    expect(page.locator("[data-side=pt] .highlight")).to_contain_text("986")
    assert urlsplit(page.url).query == "article=986"
    pane = page.locator("[data-side=pt]")
    pane.locator("[data-next]").click()
    expect(pane.locator(".position")).to_contain_text("5474")
    pane.locator("[data-prev]").click()
    expect(pane.locator(".position")).to_contain_text("5414")
    pane.locator(".source-nav select").select_option(value="5388")
    expect(pane.locator(".highlight")).to_contain_text("982")
    page.reload()
    expect(pane.locator(".highlight")).to_contain_text("982")
    fit()
    for target, part in [
        ("45420/?item=5", "1/94/M"),
        ("17332/?passage=appendix", "澳門民用航空局"),
        ("2390/?article=20&utm_source=demo", "第二十條"),
    ]:
        open_page("/sources/" + target)
        expect(page.locator("[data-side=cn] .highlight")).to_contain_text(part)
        fit()
    open_page("/sources/print-8f5ce124dceadfa1/")
    expect(page.locator(".caution").first).to_be_visible()
    expect(page.locator(".scroller")).to_have_count(0)
    open_page("/pt/")
    open_page("/pt/methodology/")
    assert not errors and not outside, (errors, outside)
    page.close()


def fallback(browser, root):
    page = browser.new_page(base_url=root, java_script_enabled=False, viewport={"width": 360, "height": 800})
    page.goto("/")
    expect(page.locator(".navigation")).to_be_visible()
    expect(page.locator(".feature")).to_have_count(3)
    page.goto("/findings/")
    expect(page.locator("#studies a:visible")).to_have_count(31)
    page.goto("/findings/hourly-pay/")
    expect(page.locator("#v0")).to_be_disabled()
    expect(page.locator("#weighted")).to_have_text("35.20")
    page.goto("/basic-law/1/")
    expect(page.locator("[data-side=cn] .legal")).to_be_visible()
    expect(page.locator("[data-side=pt] .legal")).to_be_visible()
    page.goto("/sources/17551/")
    expect(page.locator("[data-side=cn] .scroller p")).to_have_count(40)
    expect(page.locator(".official a").first).to_be_visible()
    page.close()


def retry(browser, root):
    page = browser.new_page(base_url=root)
    page.route("**/texts/*.json", lambda route: route.abort(), times=1)
    page.goto("/sources/17551/?article=986")
    expect(page.locator(".source-status button")).to_be_visible()
    page.click(".source-status button")
    expect(page.locator(".highlight")).to_have_count(2)
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="http://127.0.0.1:4182")
    parser.add_argument("--engines", default="chrome")
    parser.add_argument("--widths", default="1360,390,320")
    args = parser.parse_args()
    with sync_playwright() as api:
        for engine in args.engines.split(","):
            browser = api.chromium.launch(channel="chrome") if engine == "chrome" else getattr(api, engine).launch()
            try:
                for width in map(int, args.widths.split(",")):
                    check(browser, args.root, width)
                    print(engine, width, "OK", flush=True)
                fallback(browser, args.root)
                retry(browser, args.root)
                print(engine, "no JavaScript and retry OK", flush=True)
            finally:
                browser.close()
