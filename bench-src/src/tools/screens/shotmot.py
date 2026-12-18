import sys, base64
from playwright.sync_api import sync_playwright
F = "/tmp/claude-23901/s/122290331866/scratchpad/lo/fontroot/usr/share/fonts/opentype/urw-base35/"
r = base64.b64encode(open(F + "NimbusSans-Regular.otf", "rb").read()).decode()
bb = base64.b64encode(open(F + "NimbusSans-Bold.otf", "rb").read()).decode()
ri = base64.b64encode(open(F + "NimbusSans-Italic.otf", "rb").read()).decode()
css = (f"@font-face{{font-family:'Helvetica Neue';src:url(data:font/otf;base64,{r})}}"
       f"@font-face{{font-family:'Helvetica Neue';font-weight:700;src:url(data:font/otf;base64,{bb})}}"
       f"@font-face{{font-family:'Helvetica Neue';font-style:italic;src:url(data:font/otf;base64,{ri})}}")
width = int(sys.argv[2]) if len(sys.argv) > 2 else 1280
mac = sys.argv[3] == "mac" if len(sys.argv) > 3 else True
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": width, "height": 900}, color_scheme=("dark" if len(sys.argv) > 4 and sys.argv[4] == "dark" else "light"))
    errs = []; pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.goto("file:///local1/bryanzhou008/3d/bench-site/site/index.html")
    if mac:
        pg.add_style_tag(content=css)
    pg.add_style_tag(content="nav.top{position:static!important}")
    pg.evaluate("document.querySelectorAll('img').forEach(i=>i.loading='eager')")
    pg.wait_for_timeout(2500)
    pg.query_selector("#motivation").screenshot(path=sys.argv[1])
    print("scrollWidth", pg.evaluate("document.documentElement.scrollWidth"), "errors", errs)
    b.close()
