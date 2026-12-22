"""New viewpoints of the submitted scene: the camera leaves the filmed path and swings around the pan. blender -b scene.blend -P novel.py -- OUT SPP frame:degrees:pullback ..."""
import bpy, sys, json, os, math
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]; OUT, SPP = a[0], int(a[1]); man = json.load(open("/o/manifest.json")); sc = bpy.context.scene; os.makedirs(OUT, exist_ok=True)
print("ENGINE", sc.render.engine, sc.view_settings.view_transform)
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 5; sc.render.threads_mode = "FIXED"; sc.render.threads = 10; sc.render.use_motion_blur = False
sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 75; sc.render.image_settings.file_format = "PNG"; sc.use_nodes = False; sc.render.use_compositing = False; sc.render.use_sequencer = False
cam = bpy.data.objects.new("novel", sc.camera.data.copy()); sc.collection.objects.link(cam); src = sc.camera
for t in a[2:]:
    f, deg, pull = t.split(":"); f = int(f); sc.camera = src; sc.frame_set(f + man["video_frame_0_scene_frame"]); M = src.matrix_world.copy(); cam.data.lens = src.data.lens; cam.data.shift_x, cam.data.shift_y = src.data.shift_x, src.data.shift_y
    C = bpy.data.objects["saute_pan"].matrix_world.translation.copy(); R = Matrix.Translation(C) @ Matrix.Rotation(math.radians(float(deg)), 4, "Z") @ Matrix.Translation(-C); M2 = R @ M; p = M2.translation; M2.translation = C + (p - C) * float(pull); cam.matrix_world = M2; sc.camera = cam
    sc.render.filepath = f"{OUT}/n{f}_{deg}.png" if len(a) < 12 and "t" in OUT else f"{OUT}/{f:05d}.png"; bpy.ops.render.render(write_still=True); print("N", f, deg, flush=True)
