"""The two box labels ride with the box. This finds how far they stand aside in each frame so that they cover as little of the gap lines as possible,
and moves them only while the box moves. python3 -I ride6.py plan6.json proj.json -> ride6.json"""
import json, math, os, sys, runpy
import numpy as np
A = sys.argv[1:]; sys.argv = ["x", "lib"] + A; HERE = os.path.dirname(os.path.abspath(__file__)); O = runpy.run_path(HERE + "/overlay6.py"); plan, proj, SRC, CH = O["plan"], O["proj"], O["SRC"], O["CH"]; N = len(plan)
DX = np.arange(-200, 321, 20); DY = np.arange(-80, 31, 10); S = [(x, y) for x in DX for y in DY]; ds = np.array(S, float); ST = O["status_box"]()
def seg_in(R, a, b, pad=6.0):                         # R: n x 4 rectangles; covered share of ab
    x0, y0, x1, y1 = R[:, 0] - pad, R[:, 1] - pad, R[:, 2] + pad, R[:, 3] + pad; dx, dy = b[0] - a[0], b[1] - a[1]; t0, t1, ok = np.zeros(len(R)), np.ones(len(R)), np.ones(len(R), bool)
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if abs(p) < 1e-9: ok &= q >= 0
        elif p < 0: t0 = np.maximum(t0, q / p)
        else: t1 = np.minimum(t1, q / p)
    return np.where(ok, np.clip(t1 - t0, 0, 1), 0)
def poly_in(R, P):                                    # share of a convex polygon covered, by sampling
    P = np.array(P, float); m = np.linspace(.05, .95, 9); q = np.array([(1 - u) * (1 - v) * P[0] + u * (1 - v) * P[1] + u * v * P[2] + (1 - u) * v * P[3] for u in m for v in m]); return ((q[None, :, 0] > R[:, None, 0]) & (q[None, :, 0] < R[:, None, 2]) & (q[None, :, 1] > R[:, None, 1]) & (q[None, :, 1] < R[:, None, 3])).mean(1)
C = np.zeros((N, len(S)))
for f in range(N):
    pr = proj[str(SRC[f])]; O["RIDE"].clear(); bx = O["place"](plan[f], pr); s = {q["id"]: q for q in pr["segs"]}; fr = pr["faces"][1]; lat = [[fr[0][i] * (1 - u) * (1 - v) + fr[1][i] * u * (1 - v) + fr[2][i] * u * v + fr[3][i] * (1 - u) * v for i in (0, 1)] for u, v in ((.41, .5), (.59, .5), (.59, .95), (.41, .95))]
    RR = []
    for k in ("width", "volume"): b = np.array(bx[k]); R = b[None] + np.c_[ds, ds]; sh = np.maximum(O["EDGE"] - R[:, 0], 0) - np.maximum(R[:, 2] - (O["W"] - O["EDGE"]), 0); R[:, [0, 2]] += sh[:, None]; RR.append(R)
    for k, R in zip(("width", "volume"), RR):
        for j, q in s.items():
            if j == "volume": continue
            a, b = q["a"], q["b"]; n = len(q["vis"]); L = math.hypot(b[0] - a[0], b[1] - a[1])
            for i in range(0, n, 4):                  # short pieces, hidden pieces count less
                p0, p1 = ([a[m] + (b[m] - a[m]) * t for m in (0, 1)] for t in (i / n, min(i + 4, n) / n)); C[f] += seg_in(R, p0, p1) * L * 4 / n / 10 * (1.0 if sum(q["vis"][i:i + 4]) > 1 else .45) * (3 if j == "width" else 1)
            C[f] += 6.0 * (seg_in(R, a, b) > .55) * (sum(q["vis"]) > .5 * n)       # a line that nobody could see any more
            for p, v in ((a, q["vis"][0]), (b, q["vis"][-1])): C[f] += ((np.abs(p[0] - (R[:, 0] + R[:, 2]) / 2) < (R[:, 2] - R[:, 0]) / 2 + 10) & (np.abs(p[1] - (R[:, 1] + R[:, 3]) / 2) < CH / 2 + 10)) * (3.0 if v else 1.2)
        C[f] += 2.5 * poly_in(R, lat) + 6 * poly_in(R, [(310, 285), (790, 230), (820, 535), (360, 605)]) + 2.0 * poly_in(R, [(870, 95), (985, 95), (985, 490), (870, 490)]) + 2.5 * poly_in(R, [(1386, 400), (1565, 400), (1565, 495), (1386, 495)])
        for j, o in bx.items():
            if j in ("width", "volume"): continue
            g = np.maximum(np.maximum(R[:, 0], o[0]) - np.minimum(R[:, 2], o[2]), np.maximum(R[:, 1], o[1]) - np.minimum(R[:, 3], o[3])); C[f] += np.where(g < 10, 200, np.where(g < 16, 1.0, 0)); m = [s[j]["a"][i] + (s[j]["b"][i] - s[j]["a"][i]) * O["TL"].get(j, .5) for i in (0, 1)]; C[f] += .5 * seg_in(R, O["edge_of"](o, m), m, 2)
    C[f] += .014 * np.abs(ds[:, 0]) + .02 * np.abs(ds[:, 1])
key = [tuple(plan[f]["box"].values()) for f in range(N)]; mv = np.array([0] + [abs(key[f][0] - key[f - 1][0]) + abs(key[f][1] - key[f - 1][1]) + 200 * abs(key[f][2] - key[f - 1][2]) for f in range(1, N)]); mv = np.convolve(mv, np.ones(9) / 9, "same")
h0 = [i for i, f in enumerate(plan) if f["phase"] == "hold"]; hm = np.where(np.abs(ds[:, 0]) <= 60, C[h0].mean(0), 1e9).argmin(); C[h0] += np.where(np.arange(len(S)) == hm, 0, 1e4)      # the clip loops, so both holds share one place
D2 = ((ds[:, None] - ds[None]) ** 2).sum(-1); J = C[0].copy(); B = []
for f in range(1, N): lam = .012 if mv[f] > .15 else .6; T = J[:, None] + lam * D2; i = T.argmin(0); B.append(i); J = T[i, np.arange(len(S))] + C[f]
p = [int(J.argmin())]
for i in B[::-1]: p.append(int(i[p[-1]]))
P = ds[p[::-1]]; g = np.exp(-.5 * (np.arange(-24, 25) / 9.0) ** 2); g /= g.sum(); Q = np.stack([np.convolve(np.pad(P[:, i], 24, "edge"), g, "valid") for i in (0, 1)], 1); Q[-1] = Q[0] if np.abs(Q[-1] - Q[0]).max() < 1 else Q[-1]
w = np.clip((np.arange(N) - (N - 26)) / 25, 0, 1)[:, None]; Q += (Q[0] - Q[-1]) * w * w * (3 - 2 * w)
json.dump([[round(float(x), 2), round(float(y), 2)] for x, y in Q], open(HERE + "/ride6.json", "w")); z = S.index((0, 0)); print("mean cost standing still", round(C[:, z].mean(), 2), "riding", round(C[np.arange(N), p[::-1]].mean(), 2)); print("offsets", {f: tuple(np.round(Q[f]).astype(int).tolist()) for f in (0, 40, 90, 119, 160, 210, 254, 300, 336, 350, 365, 381, 390, 400, 410, 420, 430, 449)}, "largest step per frame", round(float(np.abs(np.diff(Q, axis=0)).max()), 2), "px; ends differ by", np.abs(Q[0] - Q[-1]).round(1).tolist())
