# render camera flights: shots.py NAME W H SPP START STEP   (cameras in shots/NAME.json: list of [R 3x3 world->cam (x right,y down,z fwd), C, f_px for H=1920])
import os,sys,json; os.environ['NOMAIN']='1'; exec(open('/local1/bryanzhou008/3d/bench-site/twin/twin.py').read())
a=sys.argv[sys.argv.index('--')+1:]; name=a[0]; w,h,spp,st,step=map(int,a[1:6]); S=json.load(open(R+f'shots/{name}.json')); O=R+f'shots/{name}/'; os.makedirs(O,exist_ok=True); build(); s=bpy.context.scene; setup(w,h,spp,trans=True); exr(); s.render.image_settings.color_mode='RGBA'
c=bpy.data.cameras.new('c'); c.sensor_fit='VERTICAL'; c.sensor_height=24; c.clip_start=.01; o=bpy.data.objects.new('c',c); s.collection.objects.link(o); s.camera=o; M3=Matrix(((1,0,0),(0,-1,0),(0,0,-1)))
for i in range(st,len(S),step):
    p=O+f'{i:04d}.exr'
    if os.path.exists(p): continue
    open(p,'w').close(); Rm,C,f=S[i]; c.lens=f*24/1920; o.matrix_world=Matrix.Translation(Vector(C))@(Matrix(np.array(Rm).reshape(3,3).T.tolist())@M3).to_4x4(); s.render.filepath=p; bpy.ops.render.render(write_still=True)
print('SHOT DONE',name)
