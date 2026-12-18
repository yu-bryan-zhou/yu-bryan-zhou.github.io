import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, w, scheme in [("desk", 1280, "light"), ("dark", 1280, "dark"), ("phone", 390, "light")]:
            pg = await b.new_page(viewport={"width": w, "height": 900}, color_scheme=scheme)
            errs = []; pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto("file://" + sys.argv[1] + "/page/index.html"); await pg.wait_for_timeout(1500)
            sw = await pg.evaluate("document.documentElement.scrollWidth"); print(name, "scrollWidth", sw, "errors", errs[:3])
            await pg.screenshot(path=f"shots/{name}-top.png")
            for sel, tag in [("#s06 h3", "chart"), ("#s06-q19", "q19"), ("#s10-q17", "s10q17")]:
                el = pg.locator(sel).first; await el.scroll_into_view_if_needed(); await pg.wait_for_timeout(400)
                await pg.screenshot(path=f"shots/{name}-{tag}.png")
        await b.close()
asyncio.run(main())
