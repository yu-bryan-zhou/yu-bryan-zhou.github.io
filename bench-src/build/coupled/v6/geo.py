"""Geometry and shader helpers. All lengths in mm; meshes are stored in metres."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
MM = 0.001; sc = bpy.context.scene

def srgb(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))
def link(o, parent=None):
    sc.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), rot=0.0, parent=None):
    e = link(bpy.data.objects.new(name, None), parent); e.location = Vector(loc) * MM; e.rotation_euler = (0, 0, math.radians(rot)); return e
def mesh(name, V, F, mat=None, parent=None, flat=(), angle=38):
    """flat = indices of faces that are truly flat (caps): they keep their own normal, so big faces stay clean."""
    me = bpy.data.meshes.new(name); me.from_pydata((np.asarray(V, float) * MM).tolist(), [], [[int(i) for i in f] for f in F])
    s = np.ones(len(F), bool); s[list(flat)] = False; me.polygons.foreach_set("use_smooth", s); me.set_sharp_from_angle(angle=math.radians(angle)); me.update()
    o = link(bpy.data.objects.new(name, me), parent)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None: me.materials.append(m)
    return o

def ring(w, d, r, n=12, cx=0.0, cy=0.0):
    """rounded rectangle outline, counter-clockwise, true arcs; r may be one radius or four (++, -+, --, +-)."""
    R = [r] * 4 if np.isscalar(r) else list(r); P = []
    for (sx, sy, a0), q in zip(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)), R):
        q = max(q, 1e-3); a = np.radians(a0 + np.linspace(0, 90, n + 1)); P.append(np.c_[cx + sx * (w / 2 - q) + q * np.cos(a), cy + sy * (d / 2 - q) + q * np.sin(a)])
    return np.concatenate(P)
def loft(name, rings, mat=None, parent=None, caps=(1, 1), angle=38, closed=False):
    R = [np.asarray(r, float) for r in rings]; n = len(R[0]); V = np.concatenate(R); F = []; m = len(R)
    for j in range(m if closed else m - 1):
        a, b = j * n, ((j + 1) % m) * n; F += [(a + k, a + (k + 1) % n, b + (k + 1) % n, b + k) for k in range(n)]
    flat = []
    if caps[0]: flat.append(len(F)); F.append(list(range(n))[::-1])
    if caps[1]: flat.append(len(F)); F.append([(m - 1) * n + k for k in range(n)])
    return mesh(name, V, F, mat, parent, flat, angle)
def prof(z0, z1, rb=0.0, rt=0.0, n=5, rbz=None, rtz=None):
    """(inset, z) profile of a solid with bottom fillet rb and top fillet rt (rbz, rtz: elliptic heights)."""
    rbz = rb if rbz is None else rbz; rtz = rt if rtz is None else rtz; t = np.linspace(0, np.pi / 2, n + 1); P = []
    P += [(rb * (1 - math.sin(a)), z0 + rbz * (1 - math.cos(a))) for a in t] if rb else [(0, z0)]
    P += [(rt * (1 - math.cos(a)), z1 - rtz * (1 - math.sin(a))) for a in t] if rt else [(0, z1)]
    return P
def rr(name, w, d, r, pr, mat=None, parent=None, cx=0.0, cy=0.0, n=12, caps=(1, 1), angle=38):
    f = lambda i: max(r - i, .02) if np.isscalar(r) else [max(q - i, .02) for q in r]
    return loft(name, [np.c_[ring(w - 2 * i, d - 2 * i, f(i), n, cx, cy), np.full(4 * (n + 1), z)] for i, z in pr], mat, parent, caps, angle)
def lathe(name, pr, mat=None, parent=None, n=160, caps=(1, 1), axis="z", angle=38, mi=None):
    """pr = [(radius, height)...] from bottom to top (outside), revolved around the axis."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); R = []
    for r, z in pr:
        c = np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)]; R.append(c if axis == "z" else c[:, [2, 0, 1]])
    o = loft(name, R, mat, parent, caps, angle)
    if mi is not None:
        idx = np.repeat(np.asarray(mi), n); idx = np.r_[idx, [mi[0]] * caps[0], [mi[-1]] * caps[1]]; o.data.polygons.foreach_set("material_index", idx.astype(np.int32))
    return o
def fillet(P, r, n=5):
    """round the inner corners of an open polyline [(x, y)], per-corner radius r (scalar or list)."""
    P = [np.array(p, float) for p in P]; R = [r] * len(P) if np.isscalar(r) else r; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]; la, lb = np.linalg.norm(a), np.linalg.norm(b); a, b = a / la, b / lb
        th = math.acos(np.clip(a @ b, -1, 1)); q = R[i]
        if q <= 0 or th > math.pi - 1e-3: out.append(P[i]); continue
        t = min(q / math.tan(th / 2), .49 * la, .49 * lb); q = t * math.tan(th / 2); c = P[i] + (a + b) / np.linalg.norm(a + b) * q / math.sin(th / 2)
        p0, p1 = P[i] + a * t - c, P[i] + b * t - c; w = math.atan2(p0[0] * p1[1] - p0[1] * p1[0], p0 @ p1)
        out += [c + np.array([p0[0] * math.cos(w * k / n) - p0[1] * math.sin(w * k / n), p0[0] * math.sin(w * k / n) + p0[1] * math.cos(w * k / n)]) for k in range(n + 1)]
    return [tuple(p) for p in out + [P[-1]]]
def spline(P, m=12):
    """Catmull-Rom through 3-D points."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.linspace(0, 1, m, endpoint=False): out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])
def sweep(name, path, sec, mat=None, parent=None, up=(0, 0, 1), scale=None, caps=(1, 1), angle=45):
    """sweep a 2-D section [(side, up)] along a 3-D path."""
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S = np.asarray(sec, float); u = np.array(up, float); R = []
    for i, (p, t) in enumerate(zip(P, T)):
        u = u - (u @ t) * t; u /= np.linalg.norm(u); s = np.cross(t, u); k = 1 if scale is None else scale[i]; R.append(p + k * (S[:, :1] * s + S[:, 1:] * u))
    return loft(name, R, mat, parent, caps, angle)
def circle(r, n=20): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.c_[r * np.cos(a), r * np.sin(a)]
def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name; return objs[0]
def cut(o, cutters, op="DIFFERENCE"):
    """boolean, applied at once; the flat faces keep their flat shading."""
    for c in cutters:
        m = o.modifiers.new("cut", "BOOLEAN"); m.operation = op; m.object = c; m.solver = "EXACT"
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear(); o.data = me; [bpy.data.objects.remove(c) for c in cutters]; return o
def uv(o, fn, name="UVMap"):
    me = o.data; l = me.uv_layers.new(name=name); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); co = np.empty(3 * len(me.vertices), np.float32); me.vertices.foreach_get("co", co)
    U = np.asarray(fn(co.reshape(-1, 3)[vi] / MM), np.float32); l.data.foreach_set("uv", U.ravel()); return o
def volume(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); bm = bmesh.new(); bm.from_mesh(ev.to_mesh()); bm.transform(o.matrix_world); v = bm.calc_volume(signed=False); bm.free(); ev.to_mesh_clear(); return v / MM ** 3

class Mat:
    """small node-graph writer."""
    def __init__(s, name, **k):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.N, s.L = s.m.node_tree.nodes, s.m.node_tree.links; s.p = s.N["Principled BSDF"]; s.set(**k)
    def put(s, sock, v):
        if hasattr(v, "node"): s.L.new(v, sock)
        else: sock.default_value = (*v, 1) if sock.type == "RGBA" and len(v) == 3 else v
    def set(s, **k):
        for q, v in k.items(): s.put(s.p.inputs[q.replace("_", " ")], v)
        return s
    def n(s, t, ins=None, **props):
        x = s.N.new("ShaderNode" + t); [setattr(x, a, b) for a, b in props.items()]
        for a, b in (ins or {}).items(): s.put(x.inputs[a], b)
        return x
    def co(s, kind="Object", scale=1.0, loc=(0, 0, 0), rot=(0, 0, 0)):
        t = s.n("TexCoord").outputs[kind]; sc_ = (scale,) * 3 if np.isscalar(scale) else scale
        return s.n("Mapping", {"Vector": t, "Scale": sc_, "Location": loc, "Rotation": rot}).outputs[0]
    def f(s, op, a, b=0.0, c=0.0, clamp=False): return s.n("Math", {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp).outputs[0]
    def mix(s, f, a, b, mode="MIX"): x = s.n("Mix", {0: f, 6: a, 7: b}, data_type="RGBA", blend_type=mode); return x.outputs[2]
    def noise(s, v, scale, detail=3.0, rough=.5, dist=0.0, out="Fac"): return s.n("TexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}).outputs[out]
    def voro(s, v, scale, out="Distance", feature="F1", rand=1.0): return s.n("TexVoronoi", {"Vector": v, "Scale": scale, "Randomness": rand}, feature=feature).outputs[out]
    def rng(s, v, a, b, c, d, smooth=True): return s.n("MapRange", {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type="SMOOTHSTEP" if smooth else "LINEAR").outputs[0]
    def xyz(s, v): x = s.n("SeparateXYZ", {0: v}); return x.outputs[0], x.outputs[1], x.outputs[2]
    def vec(s, x, y, z=0.0): return s.n("CombineXYZ", {0: x, 1: y, 2: z}).outputs[0]
    def img(s, path, v, nc=False, ext="REPEAT", out="Color", box=None):
        i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = "Non-Color" if nc else "sRGB"; t = s.n("TexImage", {"Vector": v}, image=i, extension=ext, interpolation="Cubic")
        if box is not None: t.projection = "BOX"; t.projection_blend = box
        return t.outputs[out]
    def bump(s, h, strength=.3, dist=.0002, normal=None):
        i = {"Height": h, "Strength": strength, "Distance": dist}
        if normal is not None: i["Normal"] = normal
        return s.n("Bump", i).outputs[0]
    def nmap(s, c, strength=1.0): return s.n("NormalMap", {"Color": c, "Strength": strength}).outputs[0]
    def hsv(s, c, h=.5, sat=1.0, v=1.0): return s.n("HueSaturation", {"Color": c, "Hue": h, "Saturation": sat, "Value": v}).outputs[0]
