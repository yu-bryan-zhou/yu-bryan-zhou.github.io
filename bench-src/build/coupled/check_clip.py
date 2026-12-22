"""Runs after render4.py in the same Blender: which visible meshes of different objects touch each other?"""
import bpy, sys
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get(); G = {}
def grp(o):
    r = o
    while r.parent: r = r.parent
    return r.name if r is not o else o.name.split("_")[0].split(".")[0]
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render or o.name.startswith(("table", "ghost")): continue
    e = o.evaluated_get(dg); me = e.to_mesh(); vs = [o.matrix_world @ v.co for v in me.vertices]
    if vs: G.setdefault(grp(o), []).append((o.name, BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons]),
        [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]))
    e.to_mesh_clear()
ks = sorted(G); print("CLIP groups", {k: len(G[k]) for k in ks}); n = 0
for i, a in enumerate(ks):
    for b in ks[i + 1:]:
        for na, ta, la, ha in G[a]:
            for nb, tb, lb, hb in G[b]:
                if all(la[k] <= hb[k] and lb[k] <= ha[k] for k in range(3)) and ta.overlap(tb): n += 1; print("CLIP touch", a, b, na, nb)
print("CLIP pairs touching:", n)
