Builds bench/media/mot-tasks.mp4 (1,020 frames, 34 s) and the tile pictures mt-01..16.jpg. In order:
1. `prep.sh`: source frames, then depth, object ids, normals, poses and hidden surfaces from the submitted scene.blend (Blender 4.5, scripts disabled, no network).
2. `novel.sh`: the last 60 frames from new viewpoints, plus one plain render that `color.py` fits to the submission's own colours.
3. `draw.py out LO HI`: frames. `draw.py t test K`: one test frame and tile of task K.
Encode at 810x1440, crf 26, no audio, no metadata. Poster: frame 468.
