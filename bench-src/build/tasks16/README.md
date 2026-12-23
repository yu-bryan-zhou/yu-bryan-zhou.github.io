Builds bench/media/mot-tasks.mp4 (810 x 1440, 30 fps, 1,308 frames, 43.6 s) and the tile pictures mt-01..16.jpg.

The labels come from a 3D reconstruction of the kitchen in the source film, aligned to the film (2,405 camera poses, one focal length of 1,620 px). Sizes are readings from that reconstruction; nobody has measured this kitchen with a tape. Scale comes from the wall outlet's screw spacing (97 mm) and the tile pitch (256 mm).

1. `twin*.py`, `defs.py`: the kitchen in Blender (Cycles). `mix.py` fits the light strengths to film frame 3800, `cal.py` the large surface colours, `grade.py` holds the tone curve.
2. `passes.py`: position, normal, object and material ids, and every object alone, all from the film camera. `extra.py`: the kitchen without pans, the empty kitchen, and the material spheres.
3. `mkshots.py`, `shots.py`: the two camera flights (intrinsics and pose, novel views).
4. `sam1.py`: hand and turner masks for the flow and tracking parts.
5. `seg.py` (drawing helpers in `lab.py`, projection in `pp.py`): one function per skill. `clip.py` renders and encodes the clip, `tiles.py` the tile pictures.

Times: input video 2 s, then 2.6 s per skill, in the order of the tiles. Label textures, film frames and rendered passes stay on the lab server (`bench-site/twin`).
