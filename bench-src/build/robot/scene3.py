"""v3 Cycles render. args: clip gpu frames(a:b or list) outdir w h samples"""
import bpy,sys,os,json,math,numpy as np; sys.path.insert(0,os.getcwd()); 
from mathutils import Vector,Quaternion,Matrix
a=sys.argv[sys.argv.index('--')+1:]; clip,gpu,fs,out=a[:4]; W,H,SP=(int(v) for v in a[4:7]); FPS=30
D=json.load(open(f'out/{clip}.json')); fr=D['fr']; K=D['P']['sc']; kind,VER=clip.split('_'); r,h=.041*K,.095*K; ld=lambda n: np.load(f'out/{clip}_{n}.npz') if os.path.exists(f'out/{clip}_{n}.npz') else None; SH=(ld('mugshw') if os.environ.get('WELD','1')=='1' and ld('mugshw') is not None else ld('mugsh')) if kind=='mass' else ld('glasssh'); who='mug' if kind=='mass' else 'glass'; TB=float(SH['t0']) if SH is not None else 99
s=bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; A=os.getcwd()+'/assets/'; A2=os.getcwd()+'/assets_v2/'; EV=lambda k,d: float(os.environ.get(k,d))
def mat(n,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; [setattr(b.inputs[q.replace('_',' ')],'default_value',v) for q,v in k.items()]; return m,b
def tex(k,scale,rot=0,rough=1.,nrm=.5,tint=None):
    m,b=mat(k); N,L=m.node_tree.nodes,m.node_tree.links; co=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=[scale]*3; mp.inputs['Rotation'].default_value=(0,0,rot); L.new(co.outputs['Object'],mp.inputs[0])
    def im(f,nc):
        t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load((A if os.path.exists(A+k) else A2)+k+'/'+f+'.jpg'); t.image.colorspace_settings.name='Non-Color' if nc else 'sRGB'; L.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
    c=im('Diffuse',0)
    if tint: x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*tint,1); L.new(c,x.inputs[6]); c=x.outputs[2]
    L.new(c,b.inputs['Base Color']); g=N.new('ShaderNodeMath'); g.operation='MULTIPLY'; g.inputs[1].default_value=rough; L.new(im('Rough',1),g.inputs[0]); L.new(g.outputs[0],b.inputs['Roughness']); n=N.new('ShaderNodeNormalMap'); n.inputs[0].default_value=nrm; L.new(im('nor_gl',1),n.inputs[1]); L.new(n.outputs[0],b.inputs['Normal']); return m
def obj(n,V,F,m,smooth=True,auto=None):
    d=bpy.data.meshes.new(n); d.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]); d.update(); o=bpy.data.objects.new(n,d); s.collection.objects.link(o); d.materials.append(m)
    if smooth: d.polygons.foreach_set('use_smooth',[True]*len(d.polygons))
    if auto: d.set_sharp_from_angle(angle=math.radians(auto))
    return o
# room: dim warm interior as fill, a tall window at the back right with low sun
w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; N,L=w.node_tree.nodes,w.node_tree.links; e=N.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(A2+'lythwood_room_4k.hdr'); mp=N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,math.radians(EV('ENVROT','40'))); co=N.new('ShaderNodeTexCoord'); L.new(co.outputs['Generated'],mp.inputs[0]); L.new(mp.outputs[0],e.inputs[0]); L.new(e.outputs[0],N['Background'].inputs[0]); N['Background'].inputs[1].default_value=EV('ENVS','.30')
def emis(n,c,p):
    m=bpy.data.materials.new(n); m.use_nodes=True; N=m.node_tree.nodes; N.clear(); q=N.new('ShaderNodeEmission'); q.inputs[0].default_value=(*c,1); q.inputs[1].default_value=p; o=N.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(q.outputs[0],o.inputs[0]); return m
def area(p,t,sx,sy,pw,c,cam=False):
    l=bpy.data.lights.new('a','AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=pw; l.color=c; o=bpy.data.objects.new('a',l); o.location=p; o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(o); o.visible_camera=cam; return o
SD=Vector((EV('SX','-.74'),EV('SY','-.40'),EV('SZ','-.54'))).normalized()      # travel direction of the sunlight
sun=bpy.data.lights.new('sun','SUN'); sun.energy=EV('SUN','7'); sun.color=(1,.83,.62); sun.angle=math.radians(EV('SOFT','2.4')); so=bpy.data.objects.new('sun',sun); so.rotation_euler=SD.to_track_quat('-Z','Y').to_euler(); s.collection.objects.link(so)
area((1.25,.62,.95),(.12,.02,.05),.9,1.2,EV('SKY','16'),(.80,.90,1.))      # sky seen through the window
area((-.35,-1.7,1.25),(.10,.05,.08),1.6,1.0,EV('FILL','14'),(1,.93,.85))      # soft bounce from the room behind the camera
# window frame between the sun and the worktop: shades the wall, leaves the working area lit
fm,_=mat('frame',Base_Color=(.5,.45,.4,1),Roughness=.6); PC=Vector((.12,-.02,.0))-SD*1.55; ux=Vector((-SD.y,SD.x,0)).normalized(); uz=SD.cross(ux).normalized(); uz=uz if uz.z>0 else -uz
def bar(u,v,wu,wv):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=(wu,.03,wv); o.matrix_world=Matrix.Translation(PC+ux*u+uz*v)@Matrix((ux,-SD,uz)).transposed().to_4x4()@Matrix.Diagonal((wu,.03,wv,1)); o.data.materials.append(fm); o.visible_camera=False; o.visible_glossy=False; return o
if EV('GOBO','1'):
    U0,U1,V0,V1=EV('U0','-.20'),EV('U1','.40'),EV('V0','-.21'),EV('V1','.165')
    bar((U0-2)/2,0,2+U0+1e-6 if 0 else abs(-2-U0),3); bar((U1+2)/2,0,2-U1,3); bar(0,(V1+2)/2,4,2-V1); bar(0,(V0-2)/2,4,2+V0)
    for u in [float(x) for x in os.environ.get('MU','').split(',') if x]: bar(u,0,.030,3)
wm=emis('window_glow',(1.,.94,.84),EV('GLOW','3.6')); N_=wm.node_tree.nodes; tc_=N_.new('ShaderNodeTexCoord'); sx_=N_.new('ShaderNodeSeparateXYZ'); mr_=N_.new('ShaderNodeMapRange'); L_=wm.node_tree.links; L_.new(tc_.outputs['Object'],sx_.inputs[0]); L_.new(sx_.outputs[1],mr_.inputs[0]); mr_.inputs[1].default_value=-.5; mr_.inputs[2].default_value=.5; mr_.inputs[3].default_value=EV('GLOW','3.6')*.55; mr_.inputs[4].default_value=EV('GLOW','3.6')*1.25; L_.new(mr_.outputs[0],[n_ for n_ in N_ if n_.type=='EMISSION'][0].inputs[1])
for ix_ in range(2):
    for iz_ in range(3):
        bpy.ops.mesh.primitive_plane_add(size=1,location=(EV('GX','.10')+(ix_-.5)*.150,.548,EV('GZ','.47')+iz_*.150),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.scale=(.128,.128,1); o.data.materials.append(wm); o.visible_camera=False; o.visible_diffuse=False; o.visible_transmission=False; o.visible_shadow=False; o.visible_volume_scatter=False
def nodes(m): return m.node_tree.nodes,m.node_tree.links
# worktop: scanned marble slab
mar,mb=mat('marble',Coat_Weight=.0); N,L=nodes(mar); tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); MS=EV('MSC','.70'); mp.inputs['Scale'].default_value=[MS]*3; mp.inputs['Rotation'].default_value=(0,0,EV('MROT','.5')); mp.inputs['Location'].default_value=(EV('MX','.1'),EV('MY','.35'),0); L.new(tc.outputs['Object'],mp.inputs[0]); MA=A+os.environ.get('MARBLE','Marble019'); Mn=os.path.basename(MA)
def im(f,nc):
    t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(f'{MA}/{Mn}_4K-JPG_{f}.jpg'); t.image.colorspace_settings.name='Non-Color' if nc else 'sRGB'; L.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.55; hs.inputs['Value'].default_value=1.; L.new(im('Color',0),hs.inputs['Color']); gm=N.new('ShaderNodeGamma'); gm.inputs[1].default_value=EV('MGAM','1.0'); L.new(hs.outputs[0],gm.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; q=EV('MALB','.68'); x.inputs[7].default_value=(q,q*.975,q*.94,1); x0=N.new('ShaderNodeMix'); x0.data_type='RGBA'; x0.inputs[0].default_value=EV('MSOFT','.35'); x0.inputs[7].default_value=(.78,.77,.75,1); L.new(gm.outputs[0],x0.inputs[6]); L.new(x0.outputs[2],x.inputs[6]); L.new(x.outputs[2],mb.inputs['Base Color']); g=N.new('ShaderNodeMapRange'); g.inputs[3].default_value=.09; g.inputs[4].default_value=.30; L.new(im('Roughness',1),g.inputs[0]); L.new(g.outputs[0],mb.inputs['Roughness'])
WALL=EV('WALL','.56')
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,(WALL-.52)/2,-.015)); t=bpy.context.object; t.scale=(3.2,WALL+.52,.03); bpy.ops.object.transform_apply(location=True,scale=True); b=t.modifiers.new('b','BEVEL'); b.width=.006; b.segments=5; t.data.materials.append(mar)
# glazed wall tiles, each a little out of true
rg=np.random.default_rng(3); tl,_=mat('tile',Roughness=.13,Coat_Weight=.5,Coat_Roughness=.04); N,L=nodes(tl); oi=N.new('ShaderNodeObjectInfo'); q=N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].color=(.020,.060,.050,1); q.color_ramp.elements[1].color=(.050,.115,.090,1); L.new(oi.outputs['Random'],q.inputs[0]); L.new(q.outputs[0],_.inputs['Base Color']); nn=N.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=14; tc2=N.new('ShaderNodeTexCoord'); L.new(tc2.outputs['Object'],nn.inputs[0]); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.10; bp.inputs['Distance'].default_value=.004; L.new(nn.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],_.inputs['Normal'])
TW,TH,GP=.075,.150,.0025; me=None
for i in range(-20,21):
    for j in range(7):
        if me is None: bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=(TW,.008,TH); bpy.ops.object.transform_apply(scale=True); bb=o.modifiers.new('b','BEVEL'); bb.width=.0016; bb.segments=3; bpy.ops.object.modifier_apply(modifier='b'); me=o.data; me.materials.append(tl); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
        else: o=bpy.data.objects.new('t',me); s.collection.objects.link(o)
        o.location=(i*(TW+GP),WALL,.10+j*(TH+GP)); o.rotation_euler=(rg.normal(0,.005),0,rg.normal(0,.006)); o.visible_shadow=False
gr,_=mat('grout',Base_Color=(.20,.20,.18,1),Roughness=.9); bpy.ops.mesh.primitive_plane_add(size=3,location=(0,WALL+.0015,.5),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(gr); bpy.context.object.visible_shadow=False
def disc(n,rad,ht,m,loc,rnd=.0012):
    bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=rad,depth=ht,location=(loc[0],loc[1],ht/2+.0001)); o=bpy.context.object; b=o.modifiers.new('b','BEVEL'); b.width=rnd; b.segments=4; b.limit_method='ANGLE'; o.data.materials.append(m); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
sil,_=mat('silicone',Base_Color=(.035,.040,.045,1),Roughness=.55); disc('mat',.056,.005,sil,(0,0)); wal=tex('walnut_veneer',2.2,.3,.7,.4); disc('coaster',.050,.006,wal,(D['cx'],0))
V1=os.path.abspath('../assets')+'/'; exec('')
def prop(k,loc,rot=0,sc=1.,tilt=(0,0)):
    b4=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=(A if os.path.exists(A+k) else A2 if os.path.exists(A2+k) else V1)+f'{k}/{k}.gltf'); new=[o for o in bpy.data.objects if o not in b4]; E=bpy.data.objects.new(k,None); s.collection.objects.link(E); bpy.context.view_layer.update()
    c=np.array([o.matrix_world@Vector(q) for o in new if o.type=='MESH' for q in o.bound_box]); lo,hi=c.min(0),c.max(0); off=Vector((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-(lo[2]+hi[2])/2 if k=='lemon' else -lo[2]))
    for o in new:
        if o.parent is None: o.location=o.location+off; o.parent=E
    if len(tilt)>2:
        for o in new: o.visible_shadow=False
    E.location=loc; E.rotation_euler=(tilt[0],tilt[1],rot); E.scale=[sc]*3; print('PROP',k,(hi-lo).round(3)); return E
for l_ in open(os.environ.get('PROPS','props.txt')).read().splitlines():
    if l_.strip() and l_[0]!='#': q=l_.split(); prop(q[0],tuple(float(v) for v in q[1:4]),float(q[4]),float(q[5]),tuple(float(v) for v in q[6:9]) if len(q)>7 else (0,0))
# robot
R='/data2/bryanzhou008/robodojo/hf/Assets/Robots/franka/meshes/'; parts={**{'link%d'%i:f'panda_link{i}_visuals_panda_link{i}.obj' for i in range(8)},'hand':'panda_hand_visuals_panda_hand.obj','finger1':'panda_leftfinger_visuals_panda_leftfinger.obj','finger2':'panda_rightfinger_visuals_panda_rightfinger.obj'}; B={}; M={}
for k,f in parts.items():
    b4=set(bpy.data.objects); bpy.ops.wm.obj_import(filepath=R+f,forward_axis='Y',up_axis='Z'); E=bpy.data.objects.new('B_'+k,None); s.collection.objects.link(E); E.rotation_mode='QUATERNION'; B[k]=E
    for o in bpy.data.objects:
        if o in b4 or o is E: continue
        o.parent=E
        for sl in o.material_slots:
            n=sl.material.name; c,ro,me=((.74,.735,.72),.30,0) if 'White' in n else ((.55,.56,.58),.3,.9) if 'Alum' in n else ((.74,.735,.72),.30,0) if k=='link6' and ('Rubber' in n or 'Emissive' in n) else ((.02,.02,.022),.45,0) if 'Black' in n else ((.085,.088,.092),.40,0)
            q=n.split('.')[0]+('_pad' if k=='link6' and ('Rubber' in n or 'Emissive' in n) else ''); M.setdefault(q,mat('R_'+q,Base_Color=(*c,1),Roughness=ro,Metallic=me)[0]); sl.material=M[q]
        if o.type=='MESH':
            o.data.set_sharp_from_angle(angle=math.radians(35))
            if k=='link6':      # the round control pad on the wrist looks like a maker's logo: same colour as the shell
                ix=[i_ for i_,sl in enumerate(o.material_slots) if sl.material.name.startswith('R_') and 'White' in sl.material.name][0]
                for p_ in o.data.polygons:
                    c_=p_.center
                    if c_.y>.060 and math.hypot(c_.x-.0897,c_.z)<.0345: p_.material_index=ix
                vs=o.data.vertices; P_=np.array([v.co for v in vs]); r_=np.hypot(P_[:,0],P_[:,1]); fA=lambda a_: np.stack([np.ones(len(a_)),a_[:,0],a_[:,1],a_[:,0]**2+a_[:,1]**2],1); C_=np.array([p_.center for p_ in o.data.polygons if p_.center.z>.040 and p_.normal.z>.95 and math.hypot(p_.center.x,p_.center.y)<.0205]); cf_=np.linalg.lstsq(fA(C_),C_[:,2],rcond=None)[0]; print('PROP cap fit',cf_.round(4),'residual mm',round(float(np.abs(fA(C_)@cf_-C_[:,2]).max()*1e3),3))
                for i_ in np.nonzero((P_[:,2]>.040)&(r_<.0160))[0]: vs[int(i_)].co.z-=.0015
                an_=np.arange(72)*2*math.pi/72; CV_=np.vstack([[[0,0,0]]]+[[[q_*math.cos(t_),q_*math.sin(t_),0] for t_ in an_] for q_ in(.004,.008,.012,.0155,.0174)]); CV_[:,2]=fA(CV_)@cf_+1.2e-4      # plain cover over the maker's mark on the joint cap
                CF_=[(0,1+k_,1+(k_+1)%72) for k_ in range(72)]+[(1+j_*72+k_,1+(j_+1)*72+k_,1+(j_+1)*72+(k_+1)%72,1+j_*72+(k_+1)%72) for j_ in range(4) for k_ in range(72)]; cap=obj('cap',CV_,CF_,M[[k_ for k_ in M if 'White' in k_][0]]); cap.parent=o.parent; cap.matrix_local=o.matrix_local.copy()
# mug: navy glaze outside, white inside, bare clay where broken
def glaze(n,broken):
    m,b=mat(n,Roughness=.13,Coat_Weight=.6,Coat_Roughness=.04); N,L=nodes(m); at=N.new('ShaderNodeAttribute'); at.attribute_name='rest'; sx=N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'],sx.inputs[0])
    def M(op,a,b_=None,c=None):
        x=N.new('ShaderNodeMath'); x.operation=op
        for k,v in enumerate((a,b_,c)):
            if v is None: continue
            L.new(v,x.inputs[k]) if hasattr(v,'node') else setattr(x.inputs[k],'default_value',v)
        return x.outputs[0]
    X,Y,Z=(sx.outputs[k] for k in range(3)); R_=M('SQRT',M('ADD',M('MULTIPLY',X,X),M('MULTIPLY',Y,Y))); ns=N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value=60; L.new(at.outputs['Vector'],ns.inputs[0]); wob=M('MULTIPLY',M('SUBTRACT',ns.outputs[0],.5),.0012*K)
    rin=M('ADD',R_,wob); f1=M('SMOOTH_MIN',1.,0.,.0) if 0 else None; inn=N.new('ShaderNodeMapRange'); inn.interpolation_type='SMOOTHSTEP'; L.new(rin,inn.inputs[0]); inn.inputs[1].default_value=(.041-.0018)*K; inn.inputs[2].default_value=(.041-.0009)*K; up=N.new('ShaderNodeMapRange'); L.new(Z,up.inputs[0]); up.inputs[1].default_value=.0040*K; up.inputs[2].default_value=.0046*K; navy=M('SUBTRACT',1.,M('MULTIPLY',M('SUBTRACT',1.,inn.outputs[0]),up.outputs[0])); foot=N.new('ShaderNodeMapRange'); L.new(M('ADD',Z,wob),foot.inputs[0]); foot.inputs[1].default_value=.0022*K; foot.inputs[2].default_value=.0027*K
    def mx(f,a,c):
        x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(f,x.inputs[0])
        for k,v in((6,a),(7,c)): L.new(v,x.inputs[k]) if hasattr(v,'node') else setattr(x.inputs[k],'default_value',(*v,1))
        return x.outputs[2]
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=26; n2.inputs['Detail'].default_value=3; L.new(at.outputs['Vector'],n2.inputs[0]); lp_=N.new('ShaderNodeMapRange'); lp_.interpolation_type='SMOOTHSTEP'; L.new(M('ADD',Z,M('MULTIPLY',wob,1.6)),lp_.inputs[0]); lp_.inputs[1].default_value=(.095-.0030)*K; lp_.inputs[2].default_value=(.095-.0006)*K; lp_.inputs[4].default_value=.42
    nav=mx(lp_.outputs[0],mx(n2.outputs[0],(.010,.036,.112),(.022,.068,.185)),(.30,.36,.42)); n3=N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value=55; n3.inputs['Detail'].default_value=1; L.new(at.outputs['Vector'],n3.inputs[0]); bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.18; bu.inputs['Distance'].default_value=.0012; L.new(n3.outputs[0],bu.inputs['Height']); L.new(bu.outputs[0],b.inputs['Normal']); L.new(bu.outputs[0],b.inputs['Coat Normal'])
    col=mx(foot.outputs[0],(.72,.64,.54),mx(navy,(.80,.78,.74),nav))
    if broken: a2=N.new('ShaderNodeAttribute'); a2.attribute_name='clay'; col=mx(a2.outputs['Fac'],col,(.78,.72,.63)); L.new(M('ADD',M('MULTIPLY',a2.outputs['Fac'],.7),.13),b.inputs['Roughness']); L.new(M('MULTIPLY',M('SUBTRACT',1.,a2.outputs['Fac']),.6),b.inputs['Coat Weight'])
    L.new(col,b.inputs['Base Color']); return m
def attr(o,n,ty,dat,key): a_=o.data.attributes.new(n,ty,'POINT'); a_.data.foreach_set(key,np.asarray(dat,np.float32).ravel())
def fast(n,V,F,m,auto=None):
    d=bpy.data.meshes.new(n); V=np.asarray(V,np.float32); F=np.asarray(F,np.int32)
    if n not in('fluid','dust') and len(F):      # weld points that coincide, so no sliver faces are left (they showed as thin vertical lines)
        _,i1,iv=np.unique(np.round(V.astype(float)*5e4+.25).astype(np.int64),axis=0,return_index=True,return_inverse=True); F=i1[iv.ravel()][F].astype(np.int32); F=F[(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0])]
    F=F if n in('fluid','dust') or len(F)==0 or np.einsum('ij,ij->i',V[F[:,0]].astype(float),np.cross(V[F[:,1]].astype(float),V[F[:,2]])).sum()>0 else F[:,::-1].copy(); d.vertices.add(len(V))      # faces point outward (needed for refraction)
    d.vertices.foreach_set('co',V.ravel()) if 0 else None; d.name=n
    d.vertices.foreach_set('co',V.ravel()); d.loops.add(3*len(F)); d.loops.foreach_set('vertex_index',F.ravel()); d.polygons.add(len(F)); d.polygons.foreach_set('loop_start',np.arange(0,3*len(F),3,dtype=np.int32)); d.polygons.foreach_set('use_smooth',[True]*len(F)); d.update(calc_edges=True); d.validate() if auto else None; o=bpy.data.objects.new(n,d); s.collection.objects.link(o); d.materials.append(m)
    if auto: d.set_sharp_from_angle(angle=math.radians(auto))
    return o
def clear(n,ior,rough,edge,mid):      # refractive for the eye, tinted transparent for shadow rays so light reaches the stone below
    m,b=mat(n,Base_Color=(1,1,1,1),Roughness=rough,IOR=ior,Transmission_Weight=1.); N,L=nodes(m); lp=N.new('ShaderNodeLightPath'); lw=N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; mr=N.new('ShaderNodeMapRange'); L.new(lw.outputs['Facing'],mr.inputs[0]); mr.inputs[1].default_value=.35; mr.inputs[2].default_value=.95; mr.inputs[3].default_value=mid; mr.inputs[4].default_value=edge; tr=N.new('ShaderNodeBsdfTransparent'); cc=N.new('ShaderNodeCombineColor'); [L.new(mr.outputs[0],cc.inputs[k]) for k in range(3)]; L.new(cc.outputs[0],tr.inputs[0]); mx_=N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Shadow Ray'],mx_.inputs[0]); L.new(b.outputs[0],mx_.inputs[1]); L.new(tr.outputs[0],mx_.inputs[2]); L.new(mx_.outputs[0],N['Material Output'].inputs['Surface']); return m,b
def setn(o,N):      # exact normals; zero rows keep the mesh normal
    d=o.data; n0=np.empty(len(d.vertices)*3,np.float32); d.vertices.foreach_get('normal',n0); n0=n0.reshape(-1,3); z_=np.abs(N).sum(1)<.5; N=np.where(z_[:,None],n0,N); d.normals_split_custom_set_from_vertices(N.tolist())
gz=glaze('glaze',False); gl,gb=clear('glass',1.52,0.,.10,.86); va=gl.node_tree.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value=(.10,.62,.42,1); va.inputs['Density'].default_value=EV('GLD','22'); gl.node_tree.links.new(va.outputs[0],gl.node_tree.nodes['Material Output'].inputs['Volume'])      # faint green along the edges, like real glass
cof,_=clear('coffee',1.34,0.,.90,.97); va=cof.node_tree.nodes.new('ShaderNodeVolumeAbsorption'); AB=np.array([EV('AR','460'),EV('AG','760'),EV('ABL','1420')]); dn=AB.max()/.97; va.inputs['Color'].default_value=(*(1-AB/dn),1); va.inputs['Density'].default_value=dn; cof.node_tree.links.new(va.outputs[0],cof.node_tree.nodes['Material Output'].inputs['Volume'])
cup,_=mat('coffee_cup',Base_Color=(.030,.011,.004,1),Roughness=.04,IOR=1.34)
Z=np.load('mesh/mugL.npz' if kind=='size' else 'mesh/mug.npz'); mug=fast('mug',Z['V'],Z['F'],gz); attr(mug,'rest','FLOAT_VECTOR',Z['V'],'vector'); setn(mug,np.load('mesh/mugL_n.npz' if kind=='size' else 'mesh/mug_n.npz')['N']); Z=np.load('mesh/glass.npz'); glass=fast('glass',Z['V'],Z['F'],gl,40)
ri=(.041-.0048)*K; LV=.0535 if K==1 else .0430; k=128; an=np.arange(k)*2*math.pi/k; rad=[0,.4,.8,.93,.98,1.004]; dz=[0,0,0,.0002,.0007,.0013]; cv=[(0,0,LV)]+[(ri*q*math.cos(t),ri*q*math.sin(t),LV+z_) for q,z_ in zip(rad[1:],dz[1:]) for t in an]; cf=[(0,1+i,1+(i+1)%k) for i in range(k)]+[(1+j*k+i,1+(j+1)*k+i,1+(j+1)*k+(i+1)%k,1+j*k+(i+1)%k) for j in range(len(rad)-2) for i in range(k)]; disk=obj('coffee',cv,cf,cup)
for o in(mug,glass,disk): o.rotation_mode='QUATERNION'
sh=[]; dust=None
if SH is not None:
    Z=np.load(f"mesh/{SH['mesh']}.npz"); vi=np.r_[0,np.cumsum(Z['nv'])]; fi=np.r_[0,np.cumsum(Z['nf'])]; brk=glaze('glaze_broken',True); NN=np.load(f"mesh/{SH['mesh']}_n.npz")['N'] if who=='mug' else None
    for i in range(len(Z['nv'])):
        V=Z['V'][vi[i]:vi[i+1]]; o=fast(f'sh{i}',V-SH['C'][i],Z['F'][fi[i]:fi[i+1]],gl if who=='glass' else brk,30 if who=='glass' else None); o.rotation_mode='QUATERNION'; sh.append(o)
        if who=='mug': setn(o,NN[vi[i]:vi[i+1]]); attr(o,'rest','FLOAT_VECTOR',V,'vector'); attr(o,'clay','FLOAT',Z['clay'][vi[i]:vi[i+1]],'value')
    rg=np.random.default_rng(5); clay,_=mat('clay',Base_Color=(.70,.65,.57,1),Roughness=.8); TV=np.array([(1,.1,0),(-.6,.8,.1),(-.5,-.7,0),(.1,0,.35)]); TF=np.array([(0,1,3),(1,2,3),(2,0,3),(0,2,1)]); DQ=[Quaternion(q).normalized().to_matrix() for q in SH['dq']]; DB=np.stack([(TV*rg.uniform(.5,1.4,(4,3)))@np.array(m).T for m in DQ])*SH['ds'][:,None,None]
    def dusts(t):
        p=SH['dust'][int(np.clip(round((t-TB)/.005),0,len(SH['dust'])-1))]; V=(DB+p[:,None]).reshape(-1,3); V[:,2]=np.maximum(V[:,2],1e-4); return V
    dust=fast('dust',dusts(TB),(TF[None]+4*np.arange(len(DB))[:,None,None]).reshape(-1,3),gl if who=='glass' else clay); dust.data.polygons.foreach_set('use_smooth',[False]*len(dust.data.polygons))
# coffee surface in the mug tilts with a damped slosh
sl=np.zeros((len(fr),2)); sv_=np.zeros(2); px=np.array([f['mug'][:3] for f in fr]); ac=np.gradient(np.gradient(px,.005,axis=0),.005,axis=0); kk=np.ones(13)/13; ac=np.stack([np.convolve(ac[:,q],kk,'same') for q in range(3)],1); wn=2*math.pi*3.3; x_=np.zeros(2)
for i in range(len(fr)): tg=np.clip(-ac[i,:2]/9.81,-.25,.25); sv_+=.005*(wn*wn*(tg-x_)-2*.10*wn*sv_); x_=x_+.005*sv_; sl[i]=np.clip(x_,-.22,.22)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); s.collection.objects.link(co); s.camera=co; cam.lens=EV('LENS','65' if VER=='A' else '55'); cam.clip_start=.02; co.location=tuple(float(v) for v in os.environ.get('CAM','.35,-.90,.65' if VER=='A' else '.35,-.90,.62').split(',')); tgt=Vector(tuple(float(v) for v in os.environ.get('TGT','.150,.035,.058' if VER=='A' else '.139,.032,.090').split(','))); co.rotation_euler=(tgt-co.location).to_track_quat('-Z','Y').to_euler(); cam.dof.use_dof=True; cam.dof.focus_distance=(Vector((.13,.02,.08))-co.location).dot((tgt-co.location).normalized()); cam.dof.aperture_fstop=EV('FST','6.3')
s.render.engine='CYCLES'; s.cycles.samples=SP; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.02; s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'; s.cycles.max_bounces=14; s.cycles.transmission_bounces=12; s.cycles.transparent_max_bounces=12; s.cycles.caustics_refractive=False; s.cycles.caustics_reflective=False; s.cycles.blur_glossy=.3; s.cycles.sample_clamp_indirect=6; s.cycles.volume_bounces=0
p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='CUDA'; p.get_devices()
for d in p.devices: d.use=d.type=='CUDA'
s.cycles.device='GPU'; s.render.use_persistent_data=True; s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=W,H,100; s.render.image_settings.file_format='PNG'; s.view_settings.view_transform='AgX'; s.view_settings.look=os.environ.get('LOOK','AgX - High Contrast'); s.view_settings.exposure=float(os.environ.get('EXPO','0.0'))
s.render.use_motion_blur=True; s.render.motion_blur_shutter=.3; os.makedirs(out,exist_ok=True)
FT=os.path.exists(f'out/{clip}_surf')
def put(t,f):
    i=min(int(round(t/.005)),len(fr)-1); g=fr[max(i,0)]
    def k(o,v): o.location=v[:3]; q=Quaternion(v[3:]); q=-q if o.rotation_quaternion.dot(q)<0 else q; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    for n,E in B.items(): k(E,g[n])
    k(mug,g['mug']); k(glass,g['glass']); v=g['mug']; R3=Quaternion(v[3:]).to_matrix(); up=R3@Vector((0,0,1)); c=Vector(v[:3])+up*LV; tl=up.angle(Vector((0,0,1))) if up.length else 0; disk.location=c-up*LV; n2=Vector((-sl[i][0],-sl[i][1],1)).normalized() if up.z>.9 else None
    if n2 is not None: e_=up.rotation_difference(n2); q=e_@Quaternion(v[3:]); c=Vector(v[:3])+up*LV; disk.rotation_quaternion=q; disk.location=c-(q@Vector((0,0,LV))); disk.keyframe_insert('location',frame=f); disk.keyframe_insert('rotation_quaternion',frame=f)
    else: k(disk,v)
    if SH is not None:
        j=int(np.clip(round((t-TB)/.005),0,len(SH['pose'])-1)); [k(o,q) for o,q in zip(sh,SH['pose'][j])]
def ico(n):
    v=[(0,0,1),(0,0,-1),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0)]; v=[np.array(q,float) for q in v]; f=[(0,2,4),(0,4,3),(0,3,5),(0,5,2),(1,4,2),(1,3,4),(1,5,3),(1,2,5)]
    for _ in range(n):
        mid={}; g=[]
        def md(a_,b_):
            key=(min(a_,b_),max(a_,b_))
            if key not in mid: q=v[a_]+v[b_]; v.append(q/np.linalg.norm(q)); mid[key]=len(v)-1
            return mid[key]
        for a_,b_,c_ in f: ab,bc,ca=md(a_,b_),md(b_,c_),md(c_,a_); g+=[(a_,ab,ca),(ab,b_,bc),(ca,bc,c_),(ab,bc,ca)]
        f=g
    return np.array(v),np.array(f)
BV,BF=ico(3); TH_=math.radians(70); CAPV=math.pi/3*(2-3*math.cos(TH_)+math.cos(TH_)**3); nr,ns_=7,24; CV=[(0,0,1-math.cos(TH_))]; CF=[]
for i_ in range(1,nr+1):
    a_=TH_*i_/nr; CV+=[(math.sin(a_)*math.cos(p_),math.sin(a_)*math.sin(p_),math.cos(a_)-math.cos(TH_)) for p_ in np.arange(ns_)*2*math.pi/ns_]
CV+=[(q_[0]*.99,q_[1]*.99,-.12) for q_ in CV[-ns_:]]+[(0,0,-.12)]; CV=np.array(CV); CF=[(0,1+k_,1+(k_+1)%ns_) for k_ in range(ns_)]
for i_ in range(nr): CF+=[t_ for k_ in range(ns_) for t_ in((1+i_*ns_+k_,1+(i_+1)*ns_+k_,1+(i_+1)*ns_+(k_+1)%ns_),(1+i_*ns_+k_,1+(i_+1)*ns_+(k_+1)%ns_,1+i_*ns_+(k_+1)%ns_))]
CF+=[(len(CV)-1,1+nr*ns_+(k_+1)%ns_,1+nr*ns_+k_) for k_ in range(ns_)]; CF=np.array(CF); CPH=np.arctan2(CV[:,1],CV[:,0])
SURF=os.environ.get('SURF',f'out/{clip}_surf')
fl=None; L=range(*[int(x) for x in fs.split(':')]) if ':' in fs else [int(x) for x in fs.split(',')]
for f in L:
    fp=f'{out}/{f:04d}.png'
    if os.path.exists(fp): continue
    t=f/FPS
    for o in [mug,glass,disk,*B.values(),*sh]: o.animation_data_clear()
    post=t>=TB
    for q in(-1,0,1):
        tt=t+q/FPS; tt=max(tt,TB) if post else min(tt,TB-.005) if SH is not None else tt; put(max(tt,0),f+q)
    for o in sh: o.hide_render=not post
    if SH is not None: (glass if who=='glass' else mug).hide_render=post; dust.hide_render=not post; dust.data.vertices.foreach_set('co',dusts(max(t,TB)).astype(np.float32).ravel()); dust.data.update()
    sf=f'{SURF}/{f:04d}.npz'
    if fl: bpy.data.objects.remove(fl); fl=None; bpy.ops.outliner.orphans_purge(do_recursive=False)
    has=os.path.exists(sf); disk.hide_render=has or (post and kind=='mass')
    if has:
        z=np.load(sf); V,F,vel=z['V'],z['F'],z['vel']; dr=z['drop']
        if len(dr):      # drops in the air, slightly stretched along their path
            ra=(dr[:,3]*3/4/math.pi)**(1/3); vd=z['dvel']; sp=np.linalg.norm(vd,axis=1,keepdims=True); u_=vd/np.maximum(sp,1e-6); st=1+.28*np.clip(sp,0,1.2); P_=BV[None]*ra[:,None,None]; al=(P_*u_[:,None]).sum(2,keepdims=True); P_=(P_-al*u_[:,None])/np.sqrt(st)[:,None]+al*u_[:,None]*st[:,None]; q_=(dr[:,None,:3]+P_).reshape(-1,3); q_[:,2]=np.maximum(q_[:,2],1.5e-4); F=np.vstack([F,(BF[None]+len(BV)*np.arange(len(dr))[:,None,None]).reshape(-1,3)+len(V)]); V=np.vstack([V,q_]); vel=np.vstack([vel,np.repeat(vd,len(BV),0)])
        bd=z['bead']
        if len(bd):      # drops at rest on the stone: spherical caps with a 70 degree contact angle, not perfectly round
            R_=(bd[:,3]/CAPV)**(1/3); w1=np.sin(bd[:,0]*9e3)*.16; w2=np.sin(bd[:,1]*9e3)*3.1; sh_=1+w1[:,None]*np.cos(2*CPH[None]+w2[:,None]); q_=CV[None]*R_[:,None,None]; q_[...,:2]*=sh_[...,None]; q_=q_+np.stack([bd[:,0],bd[:,1],bd[:,2]],1)[:,None]; F=np.vstack([F,(CF[None]+len(CV)*np.arange(len(bd))[:,None,None]).reshape(-1,3)+len(V)]); V=np.vstack([V,q_.reshape(-1,3)]); vel=np.vstack([vel,np.zeros((len(bd)*len(CV),3))])
        fl=fast('fluid',V,F,cof); attr(fl,'velocity','FLOAT_VECTOR',vel*EV('VB','1'),'vector')
    if os.environ.get('RAY'):
        s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); u_,v_=(float(q) for q in os.environ['RAY'].split(',')); fr_=cam.view_frame(scene=s); tr_,br_,bl_,tl_=fr_; p_=tl_+(tr_-tl_)*u_+(bl_-tl_)*v_; o_=co.matrix_world.translation; d_=(co.matrix_world.to_3x3()@p_).normalized()
        for _ in range(4):
            h_,loc_,n_,i_,ob_,mw_=s.ray_cast(dg,o_,d_)
            if not h_: break
            lp=mw_.inverted()@loc_; pm=ob_.data.polygons[i_].material_index if ob_.type=='MESH' else -1; print('FRAME RAY',ob_.name,ob_.parent.name if ob_.parent else '',ob_.material_slots[pm].material.name if pm>=0 else '',[round(q,4) for q in lp],flush=True); o_=loc_+d_*1e-4
        continue
    s.frame_set(f); s.render.filepath=fp; bpy.ops.render.render(write_still=True); print('FRAME',f,flush=True)
