"""Read per-frame depth, object ids, poses and boxes out of a submitted scene.blend (untrusted: run with --disable-autoexec, no network).
blender -b scene.blend ... -P extract.py -- OUT F0 F1 STEP   (video frame indices; crop = the whole 1080x1920 frame)"""
import bpy, sys, os, json, time
from mathutils import Matrix, Vector
OUT, F0, F1, ST = sys.argv[-4], *map(int, sys.argv[-3:]); X0, Y0, CW, CH = 0, 0, 1080, 1920; NEED = set(json.load(open("need.json")))
man = json.load(open("/o/manifest.json")); cams = json.load(open("/o/camera.json")); E = {e["id"]: e for e in man["entities"]}
sc = bpy.context.scene; vl = bpy.context.view_layer; print("ENGINE", sc.render.engine, "objs", len(bpy.data.objects), "cam", sc.camera.name)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 0
sc.render.threads_mode = "FIXED"; sc.render.threads = 12; sc.render.use_persistent_data = True; sc.render.use_motion_blur = False; sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = 0.01
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
sc.render.use_border = sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = X0 / 1080, (X0 + CW) / 1080; sc.render.border_min_y, sc.render.border_max_y = 1 - (Y0 + CH) / 1920, 1 - Y0 / 1920
vl.use_pass_z = vl.use_pass_object_index = True; vl.use_pass_normal = True; vl.use_pass_combined = False
ids = {}
for i, o in enumerate(o for o in bpy.data.objects if o.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME", "POINTCLOUD")):
    o.pass_index = i + 1; ids[i + 1] = o.name
sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"; sc.render.image_settings.color_depth = "32"; sc.render.image_settings.exr_codec = "ZIP"
sc.use_nodes = False; sc.render.use_compositing = False; sc.render.use_sequencer = False
os.makedirs(OUT, exist_ok=True); json.dump(ids, open(f"{OUT}/ids.json", "w")); rec = {}
import re
KEEP = {e["id"] for e in man["entities"] if not e.get("parent") and not re.match(r"floorboard|.*tile|.*grout|sink_|jet_|scallion|.*_wall", e["id"])} | {"wood_spatula"}
for f in range(F0, F1, ST):
    t = time.time(); sc.frame_set(f + man["video_frame_0_scene_frame"]); dg = bpy.context.evaluated_depsgraph_get(); r = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render and (f == F0 or o.name in KEEP):
            e = o.evaluated_get(dg); r[o.name] = dict(m=[round(v, 6) for row in e.matrix_world for v in row], b=[[round(v, 5) for v in c] for c in e.bound_box])
    rec[f] = r; sc.render.filepath = f"{OUT}/p{f:05d}.exr"; f in NEED and bpy.ops.render.render(write_still=True); print("F", f, round(time.time() - t, 1), flush=True)
if F0 == 3180:                                     # full surfaces of a few partly hidden objects (world space, first frame)
    import numpy as np; sc.frame_set(F0 + man["video_frame_0_scene_frame"]); dg = bpy.context.evaluated_depsgraph_get(); par = {e["id"]: e.get("parent") for e in man["entities"]}; out = {}
    def root(n):
        while par.get(n): n = par[n]
        return {"pressure_lid": "pressure_cooker", "rear_saucepan_lid": "rear_saucepan", "cooker_liner": "pressure_cooker"}.get(n, n)
    for o in bpy.data.objects:
        g = root(o.name)
        if o.type == "MESH" and not o.hide_render and g in ("pressure_cooker", "rear_saucepan", "red_lid_jar", "dark_sauce", "barbecue_seasoning", "small_sauce_bottle", "pepper_mill", "tall_gold_cap", "yellow_oil", "olive_bottle", "green_sauce_bottle"):
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); M = np.array(e.matrix_world); v = np.array([x.co for x in me.vertices]).reshape(-1, 3); t = np.array([x.vertices for x in me.loop_triangles]).reshape(-1, 3)
            if len(t): out.setdefault(g, []).append((v @ M[:3, :3].T + M[:3, 3])[t]); print("TRI", g, o.name, len(t))
    np.savez_compressed(f"{OUT}/tris.npz", **{k: np.concatenate(v).astype(np.float32) for k, v in out.items()})
json.dump(rec, open(f"{OUT}/obj_{F0}.json", "w")); print("DONE")
