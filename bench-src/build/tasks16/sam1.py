"""SAM 3 text masks. sam1.py OUT part/parts prompt,prompt,... frames...   -> OUT/<f>.npz: per prompt packed union masks + per-instance masks"""
import sys, os, numpy as np, torch, glob
from PIL import Image
from sam3.model_builder import build_sam3_image_model
from sam3.model.sam3_image_processor import Sam3Processor
out, part, prompts, src = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4]; k, n = map(int, part.split("/")); os.makedirs(out, exist_ok=True)
F = sorted(glob.glob(src))[k::n]; proc = Sam3Processor(build_sam3_image_model(), confidence_threshold=float(os.environ.get("TH", .4)))
for f in F:
    o = f"{out}/{os.path.basename(f)[:-4]}.npz"
    if os.path.exists(o): continue
    im = Image.open(f).convert("RGB"); d = {"shape": np.array(im.size[::-1])}
    with torch.autocast("cuda", dtype=torch.bfloat16), torch.inference_mode():
        st = proc.set_image(im)
        for p in prompts:
            proc.reset_all_prompts(st); r = proc.set_text_prompt(p, st); m = r["masks"][:, 0].cpu().numpy().astype(bool)
            if len(m): d["m:" + p] = np.packbits(m.reshape(len(m), -1), axis=1); d["s:" + p] = r["scores"].float().cpu().numpy(); d["b:" + p] = r["boxes"].float().cpu().numpy()
    np.savez_compressed(o, **d)
print("DONE", len(F))
