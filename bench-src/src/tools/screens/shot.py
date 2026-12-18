import sys
from playwright.sync_api import sync_playwright
url, out, sel = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None
w = int(sys.argv[4]) if len(sys.argv) > 4 else 1280
dark = len(sys.argv) > 5 and sys.argv[5] == "dark"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": w, "height": 900}, color_scheme="dark" if dark else "light")
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager')"); pg.wait_for_timeout(2500)
    pg.evaluate("document.querySelector('nav.top') && (document.querySelector('nav.top').style.position='static')")
    sw = pg.evaluate("document.documentElement.scrollWidth")
    if sel:
        pg.locator(sel).first.screenshot(path=out)
    else:
        pg.screenshot(path=out, full_page=True)
    print("scrollWidth", sw, "errors", errs)
    b.close()
