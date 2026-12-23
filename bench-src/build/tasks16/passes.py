# exact label passes from a film camera: position, normal, object ids, material ids, every object alone
import os,sys,json,time; os.environ['NOMAIN']='1'; sys.argv_=sys.argv; exec(open('/local1/bryanzhou008/3d/bench-site/twin/twin.py').read())
a=sys.argv[sys.argv.index('--')+1:]; F=[int(v) for v in a[0].split(',')]; solo=len(a)>1; OUT=R+'pas/'; build(); s=bpy.context.scene; vl=bpy.context.view_layer
def flat(name,kind):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],o.inputs[0])
    if kind=='white': e.inputs[0].default_value=(1,1,1,1); return m
    g=t.nodes.new('ShaderNodeNewGeometry'); v=t.nodes.new('ShaderNodeVectorMath'); v.operation='MULTIPLY_ADD'; k=1. if kind=='pos' else .5; v.inputs[1].default_value=(k,k,k); v.inputs[2].default_value=(4,4,4) if kind=='pos' else (.5,.5,.5); t.links.new(g.outputs['Position' if kind=='pos' else 'Normal'],v.inputs[0]); t.links.new(v.outputs[0],e.inputs[0]); return m
P,N,W=flat('p_pos','pos'),flat('p_nrm','nrm'),flat('p_white','white')
setup(1080,1920,1); s.render.film_transparent=True; exr(); s.render.image_settings.color_mode='RGBA'; s.render.image_settings.color_depth='32'
s.cycles.samples=1; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False; s.cycles.pixel_filter_type='BOX'; s.cycles.filter_width=.01; s.cycles.max_bounces=0
for L in bpy.data.lights: L.energy=0
s.world.node_tree.nodes['Background'].inputs[1].default_value=0
for o in bpy.data.objects:
    if o.name.startswith('flames') or o.get('part')=='hidden': o.hide_render=True
T=lambda: [o for o in bpy.data.objects if o.type in('MESH','FONT') and not o.hide_render]
def go(n,w,h): s.render.resolution_x=w; s.render.resolution_y=h; s.render.filepath=OUT+n+'.exr'; bpy.ops.render.render(write_still=True)
for f in F:
    s.camera=filmcam(f,'f%d'%f)
    vl.material_override=P; go('pos_%d'%f,1080,1920); vl.material_override=N; go('nrm_%d'%f,1080,1920)
vl.material_override=W
if solo:
    parts=sorted({o.get('part',o.name) for o in T()}); print('PARTS',parts); al=T(); s.render.image_settings.color_mode='BW'; s.render.image_settings.color_depth='16'; s.camera=bpy.data.objects['f%d'%F[0]]
    for p in parts:
        for o in al: o.hide_render=o.get('part',o.name)!=p
        s.render.image_settings.color_mode='RGBA'; go('solo_%s'%p,1080,1920)
    for o in al: o.hide_render=False
vl.material_override=None; s.render.image_settings.color_mode='RGB'
for key in ('part','mat'):
    tb=idmats(key,skipglass=key=='mat')
    for f in F:
        s.camera=bpy.data.objects['f%d'%f]; s.render.resolution_x=2160; s.render.resolution_y=3840; s.render.filepath=OUT+'%s_%d.exr'%(key,f); bpy.ops.render.render(write_still=True)
    json.dump(tb,open(OUT+key+'.json','w'))
print('PASSES DONE')
