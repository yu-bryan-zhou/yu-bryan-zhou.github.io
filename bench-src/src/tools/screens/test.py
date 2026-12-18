import sys, zipfile, os, base64
sys.path.insert(0, "/local1/bryanzhou008/3d/bench-site/build")
import pptx2svg as P
D = "/tmp/claude-23901/s/122290331866/scratchpad/p2s"
deck = P.Deck("/local1/bryanzhou008/3d/all-data/real2simbench-handoff-2026-12-17/extracted/Real2SimBench-agent-handoff-expanded/presentation/proposal.pptx")
os.makedirs(D + "/media", exist_ok=True)
def href(n):
    p = D + "/media/" + n
    if not os.path.exists(p):
        open(p, "wb").write(deck.z.read("ppt/media/" + n))
    return "media/" + n
fonts = "/tmp/claude-23901/s/122290331866/scratchpad/lo/fontroot/usr/share/fonts/opentype/urw-base35/"
css = f"""@font-face{{font-family:"Nimbus Sans";src:url(data:font/otf;base64,{base64.b64encode(open(fonts+"NimbusSans-Regular.otf","rb").read()).decode()})}}
@font-face{{font-family:"Nimbus Sans";font-weight:700;src:url(data:font/otf;base64,{base64.b64encode(open(fonts+"NimbusSans-Bold.otf","rb").read()).decode()})}}
body{{margin:0;background:#fff}} svg{{display:block;width:1440px;height:810px;border-bottom:4px solid red}}"""
parts = []
for n in [int(a) for a in sys.argv[1:]]:
    c = P.Converter(deck, n, href)
    parts.append(c.svg((0, 0, 1440, 810), f"slide {n}").replace("font-family:'Helvetica Neue',Helvetica,Arial,", 'font-family:'))
open(D + "/test.html", "w").write(f"<!doctype html><meta charset=utf-8><style>{css}</style>" + "".join(parts))
