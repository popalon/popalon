"""Public visual smoke test. Capture only the profile README, never account UI."""
import time
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright


def verify(browser, theme):
    context = browser.new_context(color_scheme=theme, reduced_motion="no-preference",
                                  viewport={"width": 1366, "height": 900}, locale="en-US")
    page = context.new_page()
    page.set_default_timeout(12000)
    for attempt in range(4):
        page.goto("https://github.com/popalon", wait_until="domcontentloaded")
        entry = page.locator("article.markdown-body, .markdown-body").filter(has_text="Разбираю сбои").first
        if entry.count():
            break
        if attempt < 3:
            time.sleep(8)
    entry.wait_for(state="visible")
    images = entry.locator("img")
    assert images.count() == 14, images.count()
    alt = images.evaluate_all("els => els.map(el => el.alt)")
    assert len(set(alt[:13])) == 13 and all(alt)
    for index in range(14):
        img = images.nth(index)
        img.scroll_into_view_if_needed()
        img.evaluate("img => img.decode()")
        assert img.evaluate("img => img.naturalWidth > 0 && img.naturalHeight > 0")
    assert entry.bounding_box()["height"] < 650
    activity = entry.locator("picture img")
    assert theme in activity.evaluate("img => img.currentSrc")
    entry.screenshot(path=f"profile-{theme}.png", animations="allow")
    first = activity.screenshot(animations="allow")
    time.sleep(1.2)
    second = activity.screenshot(animations="allow")
    entry.screenshot(path=f"profile-{theme}-motion.png", animations="allow")
    assert first != second, "Static activity graphic"
    print("THEME_PASS", theme, len(alt), round(entry.bounding_box()["height"]))
    if theme == "light":
        link = urljoin(page.url, entry.get_by_role("link", name="English", exact=True).get_attribute("href"))
        assert link == "https://github.com/popalon/popalon/blob/main/README.en.md"
        page.goto(link, wait_until="domcontentloaded")
        english = page.locator(".markdown-body").filter(has_text="I trace application failures").first
        english.wait_for(state="visible")
        back = english.get_by_role("link", name="Русский", exact=True).get_attribute("href")
        assert urljoin(page.url, back).endswith("/popalon/popalon/blob/main/README.md")
        print("LANGUAGE_PASS")
    context.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    failures = []
    for theme in ("light", "dark"):
        try:
            verify(browser, theme)
        except Exception as exc:
            print(theme, type(exc).__name__, str(exc)[:250])
            failures.append(theme)
    browser.close()
    if failures:
        raise SystemExit("Check failed: " + ", ".join(failures))
