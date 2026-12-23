# make6.sh   rebuild order for the desk clip (Blender 4.5 in r2s-base.sif; labels and textures with the conda Python). Long steps run in the background.
cd /local1/bryanzhou008/3d/bench-site/coupled-video/v6; P=/local1/bryanzhou008/miniconda3/bin/python; g=${1:-2}
# 1  assets, CC0 from Poly Haven, checked by md5:  python3 -I fetch6.py assets tex:oak_veneer_05 tex:walnut_veneer_02 tex:rough_linen tex:hessian_380 model:potted_plant_04 hdri:brown_photostudio_04 hdri:champagne_castle_1
# 2  textures
$P -I wall6.py; $P -I tex6.py keys phone spines box
# 3  positions that give the wanted gaps, box volume from the mesh, 450-frame plan
$P -I plan6.py solve; ./r.sh $g props; $P -I plan6.py
# 4  the grey model shown on the laptop, then the screen
mkdir -p test; ./r.sh $g clay $PWD/test/clay.png; $P -I clay6.py; $P -I tex6.py screen
# 5  labels against the meshes, in mm
TAIL=30 ./r.sh $g verify $PWD/plan6.json 0,40,62,93,119,150,170,193,222,254,300,320,336,345,360,381,397,405,430,449 | grep VERIFY
# 6  frames (about 45 minutes on two free cards), then labels, video, poster, sheet
GPUS="$g" ./seq6.sh; ./finish6.sh
