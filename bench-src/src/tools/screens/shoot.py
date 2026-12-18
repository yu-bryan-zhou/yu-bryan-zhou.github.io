import sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1440, "height": 810})
    errs = []; pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto("file:///tmp/claude-23901/s/122290331866/scratchpad/p2s/test.html"); pg.wait_for_timeout(1500)
    print("fonts", pg.evaluate("document.fonts.check('16px \"Nimbus Sans\"')"))
    for i, el in enumerate(pg.query_selector_all("svg")):
        el.screenshot(path=f"/tmp/claude-23901/s/122290331866/scratchpad/p2s/s{i}.png")
    print("errors", errs)
    b.close()
