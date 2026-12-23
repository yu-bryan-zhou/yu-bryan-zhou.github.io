# extra stills from the film camera: behind (pans hidden to the camera), empty (all loose objects hidden to the camera), balls (material spheres)
import os,sys,json; os.environ['NOMAIN']='1'; exec(open('/local1/bryanzhou008/3d/bench-site/twin/twin.py').read())
a=sys.argv[sys.argv.index('--')+1:]; F=int(a[0]); modes=a[1].split(','); W,H,SPP=map(int,a[2:5]); OUT=R+'pas/'; build(); s=bpy.context.scene
FIX={'wall','counter','stove','grate','burner','griddle','knob','cabinet','outlet','plug','hidden'}
al=[o for o in bpy.data.objects if o.type in('MESH','FONT','CURVE')]
setup(W,H,SPP,trans=True); exr(); s.render.image_settings.color_mode='RGBA'; s.camera=filmcam(F,'f%d'%F)
def go(n): s.render.filepath=OUT+n+'.exr'; bpy.ops.render.render(write_still=True); print('EXTRA',n)
def hide(f):
    for o in al: o.visible_camera=not f(o.get('part',o.name))
if 'behind' in modes: hide(lambda p:p in('pan','eggs','saucepan')); go('behind_%d'%F)
if 'empty' in modes: hide(lambda p:p not in FIX); go('empty_%d'%F)
if 'under' in modes:   # nothing on the stove or the counter, also not in the light
    for o in al: o.visible_camera=True; o.hide_render=o.get('part',o.name) not in FIX or o.get('part')=='hidden'
    go('under_%d'%F)
if 'nopans' in modes:
    for o in al: o.visible_camera=True; o.hide_render=o.get('part',o.name) in('pan','eggs','saucepan','hidden')
    go('nopans_%d'%F)
if 'balls' in modes:
    B=a[5].split(','); r=.03
    for o in al: o.hide_render=True
    for o in list(bpy.data.objects):
        if o.type=='LIGHT': o.hide_render=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); s.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    def area(loc,size,e,to=(0,0,0)):
        l=bpy.data.lights.new('k','AREA'); l.shape='RECTANGLE'; l.size=size[0]; l.size_y=size[1]; l.energy=e; o=bpy.data.objects.new('k',l); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o)
    area((-.16,-.16,.20),(.12,.16),1.1); area((.22,-.05,.10),(.05,.22),.5); area((0,.2,.12),(.3,.05),.5)
    c=bpy.data.cameras.new('b'); c.type='ORTHO'; c.ortho_scale=2*r*1.06; c.clip_start=.001; o=bpy.data.objects.new('b',c); o.location=(0,-.4,.0); o.rotation_euler=(math.pi/2,0,0); s.collection.objects.link(o); s.camera=o; s.render.resolution_x=s.render.resolution_y=360
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128,ring_count=64,radius=r); q=bpy.context.object; bpy.ops.object.shade_smooth()
    print('MATS',sorted(m.name for m in bpy.data.materials if 'l' in m.name))
    for m in B:
        if m not in bpy.data.materials: print('NO',m); continue
        q.data.materials.clear(); q.data.materials.append(bpy.data.materials[m]); go('ball_'+m)
print('EXTRA DONE')
