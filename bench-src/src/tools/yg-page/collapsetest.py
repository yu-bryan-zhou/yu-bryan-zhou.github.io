import asyncio, sys
from playwright.async_api import async_playwright
JS_STATE = """() => [...document.querySelectorAll('details.scene')].map(s => ({id: s.id, open: s.open,
  videosVisible: [...s.querySelectorAll('.trio video')].filter(v => v.getBoundingClientRect().height > 50).length,
  subOpen: [...s.querySelectorAll('details.sub')].filter(d => d.open).length, subs: s.querySelectorAll('details.sub').length,
  cardsOpen: [...s.querySelectorAll('details.q')].filter(d => d.open).length}))"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for name, w in [("desk", 1280), ("phone", 390)]:
            pg = await b.new_page(viewport={"width": w, "height": 900})
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto("file://" + sys.argv[1] + "/page/index.html"); await pg.wait_for_timeout(1500)
            print(name, "scrollWidth", await pg.evaluate("document.documentElement.scrollWidth"), "errors", errs)
            for r in await pg.evaluate(JS_STATE): print(" ", r)
            await pg.screenshot(path=f"shots/{name}-collapsed-top.png")
            await pg.locator("#s10-replay").scroll_into_view_if_needed(); await pg.wait_for_timeout(300)
            await pg.screenshot(path=f"shots/{name}-collapsed-s10.png")
        # chart link opens Questions and the card
        pg = await b.new_page(viewport={"width": 1280, "height": 900})
        await pg.goto("file://" + sys.argv[1] + "/page/index.html"); await pg.wait_for_timeout(1000)
        await pg.click("#s06 details.sub:nth-of-type(2) > summary")  # open the chart
        await pg.click('#s06 svg.chart a[href="#s06-q19"]'); await pg.wait_for_timeout(800)
        print("after chart click: questions open", await pg.evaluate("document.getElementById('s06-questions').open"), "q19 open", await pg.evaluate("document.getElementById('s06-q19').open"))
        await pg.click("#s06-q19 .seek"); await pg.wait_for_timeout(2500)
        print("seek s06 q19 target 9.0 ->", await pg.evaluate("[...document.querySelectorAll('#s06 .trio video')].map(v => v.currentTime.toFixed(2))"))
        await b.close()
asyncio.run(main())
