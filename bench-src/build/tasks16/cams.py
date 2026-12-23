"""Film cameras in the twin's world frame (metres, z up). world point X -> pixel: u = f*x/z*(1+k r^2)+cx"""
import json, numpy as np
R="/local1/bryanzhou008/3d/bench-site/twin/"
class Cam:
    def __init__(s, f, cx, cy, k, Rm, t): s.f, s.cx, s.cy, s.k, s.R, s.t = f, cx, cy, k, np.array(Rm, float).reshape(3, 3), np.array(t, float)
    @property
    def C(s): return -s.R.T @ s.t
    def pc(s, X): return np.asarray(X, float) @ s.R.T + s.t
    def proj(s, X, depth=False):
        c = s.pc(X); z = c[..., 2]; x, y = c[..., 0] / z, c[..., 1] / z; d = 1 + s.k * (x * x + y * y)
        uv = np.stack([s.f * x * d + s.cx, s.f * y * d + s.cy], -1); return (uv, z) if depth else uv
    def ray(s, uv):
        uv = np.asarray(uv, float); xd, yd = (uv[..., 0] - s.cx) / s.f, (uv[..., 1] - s.cy) / s.f; x, y = xd.copy(), yd.copy()
        for _ in range(8): d = 1 + s.k * (x * x + y * y); x, y = xd / d, yd / d
        v = np.stack([x, y, np.ones_like(x)], -1) @ s.R; return v / np.linalg.norm(v, axis=-1, keepdims=True)
    def hit(s, uv, p, n):                      # ray / plane intersection
        d = s.ray(uv); C = s.C; n = np.asarray(n, float); return C + d * (((np.asarray(p, float) - C) @ n) / (d @ n))[..., None]
def load(path=R + "cams2.json"): J = json.load(open(path)); return {int(f): Cam(J["f"], J["cx"], J["cy"], J["k"], *v) for f, v in J["cams"].items()}
def tri(obs):                                  # obs = [(Cam, (u, v)), ...] -> point, mean angular miss in mm
    A = np.zeros((3, 3)); b = np.zeros(3); L = [(c.C, c.ray(np.array(uv, float))) for c, uv in obs]
    for C, d in L: M = np.eye(3) - np.outer(d, d); A += M; b += M @ C
    X = np.linalg.solve(A, b); return X, float(np.mean([np.linalg.norm((np.eye(3) - np.outer(d, d)) @ (X - C)) for C, d in L]) * 1000)
