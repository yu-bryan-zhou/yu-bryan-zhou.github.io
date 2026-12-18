import asyncio, sys, subprocess, time
from playwright.async_api import async_playwright
root = sys.argv[1]
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "--bind", "127.0.0.1", "--directory", root + "/page"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for name, w in [("desk", 1280), ("phone", 390)]:
            pg = await b.new_page(viewport={"width": w, "height": 900})
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto("http://127.0.0.1:8765/index.html"); await pg.wait_for_timeout(2000)
            await pg.screenshot(path=f"shots/{name}-top2.png")
            for s in ["s06", "s10"]:
                await pg.click(f"#{s} .play"); await pg.wait_for_timeout(4000)
                t = await pg.evaluate(f"[...document.querySelectorAll('#{s} .trio video')].map(v => [v.currentTime.toFixed(2), v.paused, v.readyState, v.videoWidth])")
                print(name, s, t)
                await pg.click(f"#{s} .play")
            # seek button
            await pg.click("#s10-q17 .seek"); await pg.wait_for_timeout(3500)
            t = await pg.evaluate("[...document.querySelectorAll('#s10 .trio video')].map(v => v.currentTime.toFixed(2))")
            print(name, "seek s10 q17 (29.4 s):", t, "errors", errs)
            await pg.screenshot(path=f"shots/{name}-seek.png")
        await b.close()
try:
    asyncio.run(main())
finally:
    srv.terminate()
