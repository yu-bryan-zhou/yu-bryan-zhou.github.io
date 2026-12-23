# ---------------- lights, camera, render
def area(name,loc,target,size,power,color,sy=None,spread=180,cam=False):
    L=bpy.data.lights.new(name,'AREA'); L.energy=power; L.color=color; L.size=size; L.spread=rad(spread)
    if sy: L.shape='RECTANGLE'; L.size_y=sy
    o=bpy.data.objects.new(name,L); coll('light').objects.link(o); o.location=loc; d=Vector(target)-Vector(loc); o.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; return o
LIGHTS=['lamp','ceilA','ceilB','ceilC','fill','hoodL','back','world']
def lights(mix=None):
    W=(1,1,1)
    area('lamp',(.250,-.385,.440),(.250,-.385,0),.045,3.,W,.095); area('ceilA',(1.30,-1.10,2.05),(.30,-.45,0),.5,45,W); area('ceilB',(.85,-2.35,2.05),(.35,-.6,0),.6,45,W); area('ceilC',(2.3,-.45,2.05),(.4,-.4,0),.6,45,W)
    area('fill',(2.1,-1.9,1.15),(.3,-.4,.1),1.6,20,W); area('hoodL',(.24,-.86,.437),(.24,-.86,0),.09,3.,W,.45); area('back',(.09,-.60,.470),(.05,-.35,.1),.12,2.,W,.5)
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.3
    dk=plain('hidden',(.30,.29,.27),.35,.6)
    for n,c,s in (('mwave',(200,-830,650),(400,760,385)),('upcab',(165,-215,790),(330,420,560))):
        o=box(n,c,s,dk,2,2,'hidden',obj='hidden'); o.visible_camera=False
    p=R+'mix.json'
    if mix is None and os.path.exists(p): mix=json.load(open(p))
    if mix:
        for n,c in mix['w'].items():
            m=max(max(c),1e-6); col=[v/m for v in c]
            if n=='world': w.node_tree.nodes['Background'].inputs[0].default_value=(*col,1); w.node_tree.nodes['Background'].inputs[1].default_value*=m
            else: L=bpy.data.lights[n]; L.color=col; L.energy*=m
def only(n,base={}):
    """switch every light off except one (n=None: emissive materials only)"""
    w=bpy.context.scene.world.node_tree.nodes['Background'].inputs[1]
    if not base: base.update({L.name:L.energy for L in bpy.data.lights},world=w.default_value); base['_e']=[]
    for L in bpy.data.lights: L.energy=base[L.name] if L.name==n else 0.
    w.default_value=base['world'] if n=='world' else 0.
    for m in bpy.data.materials:
        if m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type=='BSDF_PRINCIPLED' and (nd.inputs['Emission Strength'].default_value>0 or (m.name,nd.name) in base):
                    base.setdefault((m.name,nd.name),nd.inputs['Emission Strength'].default_value); nd.inputs['Emission Strength'].default_value=base[(m.name,nd.name)] if n is None else 0.
    for o in bpy.data.objects:
        if o.name.startswith('flames'): o.hide_render=n is not None
def exr(): i=bpy.context.scene.render.image_settings; i.file_format='OPEN_EXR'; i.color_depth='16'; i.color_mode='RGB'; i.exr_codec='ZIP'
def filmcam(f,name='film'):
    J=json.load(open(R+'cams2.json')); Rm,t=J['cams'][str(f)]; Rm=np.array(Rm).reshape(3,3); t=np.array(t); C=-Rm.T@t; c=bpy.data.cameras.new(name); c.sensor_fit='VERTICAL'; c.sensor_height=24; c.lens=1620*24/1920; c.clip_start=.02; o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
    M3=Matrix(Rm.T.tolist())@Matrix(((1,0,0),(0,-1,0),(0,0,-1))); o.matrix_world=Matrix.Translation(Vector(C))@M3.to_4x4(); return o
def lookcam(C,T,lens=35,name='ext',sensor=24):
    c=bpy.data.cameras.new(name); c.sensor_fit='VERTICAL'; c.sensor_height=sensor; c.lens=lens; c.clip_start=.02; o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o); o.location=C; o.rotation_euler=(Vector(T)-Vector(C)).to_track_quat('-Z','Y').to_euler(); return o
def setup(w,h,spp,gpu=True,trans=False,exp=0.,look='AgX - Medium High Contrast'):
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.015; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.max_bounces=14; c.transmission_bounces=12; c.transparent_max_bounces=24; c.glossy_bounces=6; c.diffuse_bounces=4; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=6; c.blur_glossy=.4
    if gpu:
        p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='CUDA'; p.get_devices()
        for d in p.devices: d.use=d.type=='CUDA'
        c.device='GPU'
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.render.film_transparent=trans; s.view_settings.view_transform='AgX'; s.view_settings.look=look; s.view_settings.exposure=exp; s.render.use_persistent_data=True; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA' if trans else 'RGB'
def applygains():
    for m in bpy.data.materials:
        g=GAINS.get(m.name)
        if not g or not m.use_nodes: continue
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b is None: continue
        i=b.inputs['Base Color']; t=m.node_tree
        if i.is_linked:
            src=i.links[0].from_socket; v=t.nodes.new('ShaderNodeVectorMath'); v.operation='MULTIPLY'; v.inputs[1].default_value=g; q=t.nodes.new('ShaderNodeVectorMath'); q.operation='MINIMUM'; q.inputs[1].default_value=(.88,.88,.88); t.links.new(src,v.inputs[0]); t.links.new(v.outputs[0],q.inputs[0]); t.links.new(q.outputs[0],i)
        else: c=i.default_value; i.default_value=(min(c[0]*g[0],.9),min(c[1]*g[1],.9),min(c[2]*g[2],.9),1)
def idmats(key,skipglass=True):
    """replace every material by a flat code colour (key 'mat' or 'part'); returns the code table"""
    T={}
    for o in bpy.data.objects:
        if o.type not in('MESH','FONT') or o.hide_render: continue
        for i,sl in enumerate(o.material_slots):
            if sl.material is None: continue
            tr=False
            if skipglass and sl.material.use_nodes:
                b=next((n for n in sl.material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None); tr=b is not None and b.inputs['Transmission Weight'].default_value>.5
            k='glass' if tr and key=='mat' else sl.material.name if key=='mat' else o.get('part',o.name)
            if k not in T: T[k]=len(T)+1
            c=T[k]; n=f'id{c}'; m=bpy.data.materials.get(n)
            if m is None:
                m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=((c%8)/8+.02,((c//8)%8)/8+.02,((c//64)%8)/8+.02,1); u=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],u.inputs[0])
            sl.link='OBJECT'; sl.material=m
    return T
def idrender(path,w,h):
    s=bpy.context.scene; s.cycles.samples=1; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False; s.cycles.pixel_filter_type='BOX'; s.cycles.filter_width=.01; s.cycles.max_bounces=0; s.render.resolution_x=w; s.render.resolution_y=h
    for L in bpy.data.lights: L.energy=0
    exr(); s.render.filepath=path; bpy.ops.render.render(write_still=True)
def shadowglass():
    """glass lets light through for shadow rays, so liquids and labels stay readable"""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b is None or b.inputs['Transmission Weight'].default_value<.5: continue
        t=m.node_tree; out=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL'); lp=t.nodes.new('ShaderNodeLightPath'); mx=t.nodes.new('ShaderNodeMixShader'); tr=t.nodes.new('ShaderNodeBsdfTransparent'); col=b.inputs['Base Color'].default_value; tr.inputs[0].default_value=(col[0]**.5*.9,col[1]**.5*.9,col[2]**.5*.9,1); t.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]); t.links.new(b.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],out.inputs[0])
def build(parts='all'):
    clear(); uR,nR,uL,nL=walls(); plate('outletL',(0,0,0),uL,nL,391,190,79,124,'outlet'); plate('blankL',(0,0,0),uL,nL,676,187,86,130,'blank'); plate('switchR',(0,0,0),uR,nR,549,182,118,127,'double'); countertop(); stove(); cooker(); bottles(); pans(); cord(); lights({} if globals().get('MIXMODE') else None);
    for o in bpy.data.objects:
        if o.name.startswith('ck'): o['part']='cooker'
    applygains(); shadowglass()
if __name__=='__main__' and 'NOMAIN' not in os.environ:
    a=sys.argv[sys.argv.index('--')+1:]; mode=a[0]; MIXMODE=mode=='mix'; build(); s=bpy.context.scene
    if mode=='save': bpy.ops.wm.save_as_mainfile(filepath=R+'twin.blend'); print('SAVED',len(bpy.data.objects))
    if mode=='mix':
        f,w,spp,out=int(a[1]),int(a[2]),int(a[3]),a[4]; setup(w,w*16//9,spp); exr(); s.camera=filmcam(f)
        for n in LIGHTS+[None]: only(n); s.render.filepath=out+(n or 'emit')+'.exr'; bpy.ops.render.render(write_still=True)
    if mode=='ids':
        f,w,out=int(a[1]),int(a[2]),a[3]; setup(w,w*16//9,1); s.camera=filmcam(f); T=idmats(a[4]); idrender(out,w,w*16//9); json.dump(T,open(out.replace('.exr','.json'),'w'))
    if mode=='filmx': f,w,spp,out=int(a[1]),int(a[2]),int(a[3]),a[4]; setup(w,w*16//9,spp); exr(); s.camera=filmcam(f); s.render.filepath=out; bpy.ops.render.render(write_still=True)
    if mode=='film': f,w,spp,out=int(a[1]),int(a[2]),int(a[3]),a[4]; setup(w,w*16//9,spp); s.camera=filmcam(f); s.render.filepath=out; bpy.ops.render.render(write_still=True)
    if mode=='ext':
        # ext OUTPREFIX w h spp  C;T;lens [C;T;lens ...]   transparent background, linear EXR RGBA
        out,w,h,spp=a[1],int(a[2]),int(a[3]),int(a[4]); setup(w,h,spp,trans=True); exr(); s.render.image_settings.color_mode='RGBA'
        for i,v in enumerate(a[5:]):
            c,t,l=v.split(';'); s.camera=lookcam(tuple(map(float,c.split(','))),tuple(map(float,t.split(','))),float(l),name='x%d'%i); s.render.filepath=out+'%d.exr'%i; bpy.ops.render.render(write_still=True)
