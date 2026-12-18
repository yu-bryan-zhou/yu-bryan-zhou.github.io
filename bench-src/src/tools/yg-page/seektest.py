import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        pg = await b.new_page(viewport={"width": 1280, "height": 900})
        await pg.goto("file://" + sys.argv[1] + "/page/index.html"); await pg.wait_for_timeout(2000)
        for q, t in [("s10-q17", 29.4), ("s06-q19", 9.0)]:
            await pg.click(f"#{q} .seek"); await pg.wait_for_timeout(2500)
            v = await pg.evaluate(f"[...document.querySelectorAll('#{q.split('-')[0]} .trio video')].map(v => v.currentTime.toFixed(2))")
            print(q, "target", t, "-> after 2.5 s:", v)
        await pg.screenshot(path="shots/desk-seek.png")
        await b.close()
asyncio.run(main())
