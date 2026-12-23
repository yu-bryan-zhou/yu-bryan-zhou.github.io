# Robot failure clips, version 3

Eight clips of one task: a Franka arm lifts a mug of coffee by the handle and puts it on the wooden coaster. Each clip runs the same planned motion. In three of the four, one value of the real scene differs from the reconstruction the motion was planned on.

| Clip | What differs | What happens |
|---|---|---|
| `sim-ok` | nothing | the mug lands on the coaster |
| `sim-dist` | the wine glass stands closer to the path | the mug hits the glass, the glass falls and breaks |
| `sim-mass` | the filled mug is heavier | the mug slips out of the grip and breaks |
| `sim-size` | the mug is wider and its handle is wider | the fingers hit the handle and knock the mug over |

Version A: the glass stands beside a straight path. Version B: the glass stands in the way and the arm goes around it.

The numbers for the captions are in `captions.json`. `captions.py` computes them from the parameters the simulations ran with.

## Files

- `media/sim-<clip>_<A|B>.mp4`: 960 x 720, 30 fps, 156 frames for every clip, so all of them play in sync. `.jpg` next to each: poster.
- `sheet_A.png`, `sheet_B.png`: six frames per clip at 290 x 218.
- `captions.json`: the errors, and under `page` the caption and the description of every clip.

## How they are made

1. `rigid.py CLIP VER "{}"` (MuJoCo): arm, fingers, mug, glass, coasters. Contact and friction decide whether the grip holds and what falls.
2. `geom3.py`, `normals.py`: mug, glass and their pieces. `shards3.py` (MuJoCo): the pieces after the break. The arguments used are in `look/shards_used.txt`. `weld.py`: mug pieces that never come apart are drawn as one piece.
3. `solve.sh GPU 1.25 CLIP T0`: coffee (`coffee.py`, particles on a 1.25 mm pressure grid, plus a 1 mm thin-layer solver with surface tension and contact angle on the stone). The settings used are in `look/solve_used.txt`.
4. `resurf.sh GPU CLIP ...`: liquid surface per frame (`surf3.py`).
5. `seq.sh GPU SAMPLES clip:a:b ...`: Cycles frames, 1200 x 900, 96 samples (`scene3.py`, CUDA, no ray-tracing cores).
6. `fin.sh clip ...`: grade, encode, poster. `sheet.py`: sheets. `captions.py`: numbers and page texts. `lanes.sh` ran steps 5 and 6 for the last clips.

## What is simulated and what is not

- Simulated: arm contact, grip and slip, the falls, the pieces, the coffee.
- Set by hand: where the cracks run (computed before the clip, not from stress), and the moment of breaking (first hard contact with the worktop).
- The coffee feels the mug and the pieces. The pieces do not feel the coffee; a small outward push stands in for it.
- Coffee left on a piece of the mug is held by an added surface friction, so it comes to rest.
- The bumped wine glass in `sim-size_B` gets extra damping while it rocks back, because the rigid contact model alone let it wobble to the end of the clip.
- Spray is limited in height, and very fine spray is merged into drops of 4 microlitres or more. Friction on the stone is set higher than for clean polished stone, which keeps the puddle inside the picture.
- The arm follows a scripted motion. No trained policy is involved. In the mass and size clips the script stops when the mug is lost.

## Sources

- Poly Haven (CC0): cutting board, brass pot, wooden bowl, apple, potted plant, walnut veneer, `lythwood_room` lighting. https://polyhaven.com/license
- ambientCG (CC0): `Marble019`. https://docs.ambientcg.com/license/
- Arm model: the robot's public description files. The maker's marks are covered.
- Mug, wine glass, coasters, tiles: made for these clips.

Version A is live as `sim-*.mp4`. Version B was rendered with a wider camera (55 mm) so the hand stays in frame while it goes around the glass. Geometry, solver data and frames stay on the lab server (`bench-v2/failsim/v3`).
