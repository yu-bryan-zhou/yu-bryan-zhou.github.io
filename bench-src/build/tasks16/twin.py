"""The kitchen twin in Blender. Units: metres. Origin = wall corner on the counter. Run through twin_run.sh"""
import bpy, bmesh, math, json, sys, os, numpy as np
from mathutils import Vector, Matrix
R="/local1/bryanzhou008/3d/bench-site/twin/"; sys.path.insert(0,R)
from defs import *
MM=.001; rad=math.radians
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
COL={}
def coll(n):
    if n not in COL: c=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); COL[n]=c
    return COL[n]
def add(me,name,mat=None,col='misc',smooth=40,obj=None):
    o=bpy.data.objects.new(name,me); coll(col).objects.link(o)
    if mat is not None: me.materials.clear() if not me.materials else None; me.materials.append(mat) if len(me.materials)==0 else None
    if smooth is not None:
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=rad(smooth))
    o['part']=obj or name; return o
def mesh(name,V,Fc): me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],[tuple(f) for f in Fc]); me.validate(); me.update(); return me
# ---------- materials
def img(p,cs='sRGB'): i=bpy.data.images.load(R+'tex/'+p,check_existing=True); i.colorspace_settings.name=cs; return i
class M:
    """tiny node helper"""
    def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.n=s.t.nodes; s.b=s.n['Principled BSDF']
    def add(s,k,**kw):
        n=s.n.new(k)
        for a,v in kw.items(): setattr(n,a,v)
        return n
    def l(s,a,b): s.t.links.new(a,b)
    def set(s,**k):
        N=dict(color='Base Color',rough='Roughness',metal='Metallic',spec='Specular IOR Level',ior='IOR',trans='Transmission Weight',coat='Coat Weight',coatr='Coat Roughness',sss='Subsurface Weight',sssr='Subsurface Radius',ssss='Subsurface Scale',aniso='Anisotropic',anisor='Anisotropic Rotation',emit='Emission Color',emits='Emission Strength',alpha='Alpha',sheen='Sheen Weight')
        for a,v in k.items(): s.b.inputs[N[a]].default_value=(*v,1) if isinstance(v,(tuple,list)) and len(v)==3 and a!='sssr' else v
        return s
    def noise(s,scale=10,detail=4,rough=.5,vec=None,stretch=None):
        c=s.add('ShaderNodeTexCoord'); mp=s.add('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch or (1,1,1); s.l(c.outputs['Object'],mp.inputs['Vector']); n=s.add('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=rough; s.l(mp.outputs['Vector'],n.inputs['Vector']); return n
    def ramp(s,src,a,b,p0=0.,p1=1.):
        r=s.add('ShaderNodeMapRange'); r.inputs['From Min'].default_value=p0; r.inputs['From Max'].default_value=p1; r.inputs['To Min'].default_value=a; r.inputs['To Max'].default_value=b; s.l(src,r.inputs['Value']); return r.outputs['Result']
    def mix(s,f,a,b):
        x=s.add('ShaderNodeMix',data_type='RGBA'); s.l(f,x.inputs['Factor']) if not isinstance(f,(int,float)) else setattr(x.inputs['Factor'],'default_value',f)
        for v,i in ((a,6),(b,7)):
            if isinstance(v,tuple): x.inputs[i].default_value=(*v,1)
            else: s.l(v,x.inputs[i])
        return x.outputs[2]
    def bump(s,src,strength=.2,dist=.001,normal=None):
        b=s.add('ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist; s.l(src,b.inputs['Height'])
        if normal is not None: s.l(normal,b.inputs['Normal'])
        s.l(b.outputs['Normal'],s.b.inputs['Normal']); return b.outputs['Normal']
    def tex(s,p,cs='sRGB',uv='UVMap',ext='EXTEND',interp='Cubic'):
        u=s.add('ShaderNodeUVMap',uv_map=uv); t=s.add('ShaderNodeTexImage',image=img(p,cs),extension=ext,interpolation=interp); s.l(u.outputs['UV'],t.inputs['Vector']); return t
_mc={}
def cached(f):
    def g(*a,**k):
        key=(f.__name__,a,tuple(sorted(k.items())))
        if key not in _mc: _mc[key]=f(*a,**k)
        return _mc[key]
    return g
@cached
def plain(name,color,rough=.4,metal=0.,coat=0.,spec=.5,var=.0,bump=0.,bs=400):
    m=M(name).set(color=color,rough=rough,metal=metal,coat=coat,spec=spec)
    if var: n=m.noise(14,6,.6); m.l(m.ramp(n.outputs['Fac'],max(.02,rough-var),min(1,rough+var),.3,.7),m.b.inputs['Roughness'])
    if bump: n=m.noise(bs,3,.6); m.bump(n.outputs['Fac'],bump,.0004)
    return m.m
@cached
def glass(name,color=(1,1,1),rough=.0,ior=1.45): return M(name).set(color=color,rough=rough,trans=1.,ior=ior).m
@cached
def liquid(name,color,rough=0.,ior=1.36): return M(name).set(color=color,rough=rough,trans=1.,ior=ior).m
@cached
def steel(name,color=(.62,.60,.57),rough=.27,dirn=(1,1,1),aniso=.7,scale=900):
    m=M(name).set(color=color,metal=1.,rough=rough,aniso=aniso); n=m.noise(scale,2,.6,stretch=dirn); m.l(m.ramp(n.outputs['Fac'],rough-.05,rough+.10,.3,.7),m.b.inputs['Roughness']); m.bump(n.outputs['Fac'],.05,.0001); return m.m
@cached
def labelm(name,tex,rough=.38,gain=1.5,emit=None,gamma=1.1,coat=.15):
    m=M(name).set(rough=rough,coat=coat); t=m.tex(tex); g=m.add('ShaderNodeGamma'); g.inputs[1].default_value=gamma; m.l(t.outputs['Color'],g.inputs[0]); v=m.add('ShaderNodeVectorMath',operation='SCALE'); m.l(g.outputs[0],v.inputs[0]); v.inputs['Scale'].default_value=gain; q=m.add('ShaderNodeVectorMath',operation='MINIMUM'); m.l(v.outputs[0],q.inputs[0]); q.inputs[1].default_value=(.86,.86,.86); m.l(q.outputs[0],m.b.inputs['Base Color']); return m.m
@cached
def wood(name='beech',base=(.68,.375,.205),dark=(.55,.275,.14),ax='X'):
    m=M(name).set(rough=.46,coat=.10,coatr=.3); st=(2.2,24,24) if ax=='X' else (24,2.2,24) if ax=='Y' else (24,24,2.2)
    n=m.noise(5.5,7,.62,stretch=st); n2=m.noise(26,3,.5,stretch=tuple(v*1.4 for v in st)); c=m.mix(m.ramp(n.outputs['Fac'],0,1,.36,.66),dark,base); w_=m.add('ShaderNodeTexWave',wave_type='RINGS',rings_direction=ax,wave_profile='SAW'); w_.inputs['Scale'].default_value=62; w_.inputs['Distortion'].default_value=2.2; w_.inputs['Detail'].default_value=2.; w_.inputs['Detail Scale'].default_value=.35; tc=m.add('ShaderNodeTexCoord'); mp=m.add('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,1); mp.inputs['Location'].default_value=(0,.018,.034); mp.inputs['Rotation'].default_value=(0,.17,.12); m.l(tc.outputs['Object'],mp.inputs['Vector']); m.l(mp.outputs[0],w_.inputs['Vector']); c=m.mix(m.ramp(w_.outputs['Fac'],0,.62,.50,1.),c,dark); c=m.mix(m.ramp(n2.outputs['Fac'],0,.16,.45,.75),c,dark); m.l(c,m.b.inputs['Base Color']); m.bump(n2.outputs['Fac'],.08,.0003); return m.m
# ---------- geometry
def lathe(prof,seg=96,close=False):
    """prof [(r,z)..] in mm -> verts/faces (m). r=0 ends become fans"""
    V,Fc=[],[]; rows=[]
    for r,z in prof:
        if r<1e-6: rows.append([len(V)]); V.append((0,0,z*MM)); continue
        rows.append(list(range(len(V),len(V)+seg))); V+=[(r*MM*math.cos(2*math.pi*i/seg),r*MM*math.sin(2*math.pi*i/seg),z*MM) for i in range(seg)]
    for a,b in zip(rows[:-1],rows[1:]):
        for i in range(seg):
            j=(i+1)%seg
            if len(a)==1 and len(b)==1: continue
            if len(a)==1: Fc.append((a[0],b[j],b[i]))
            elif len(b)==1: Fc.append((a[i],a[j],b[0]))
            else: Fc.append((a[i],a[j],b[j],b[i]))
    return V,Fc
def smoothprof(P,n=6):
    """rounds the corners of a profile a little (Chaikin, end points kept)"""
    P=[tuple(map(float,p)) for p in P]
    for _ in range(2):
        Q=[P[0]]
        for a,b in zip(P[:-1],P[1:]): Q+=[(a[0]*.82+b[0]*.18,a[1]*.82+b[1]*.18),(a[0]*.18+b[0]*.82,a[1]*.18+b[1]*.82)]
        Q.append(P[-1]); P=Q
    return P
def rev(name,prof,mat,xy=(0,0),z=0,col='misc',seg=96,round_=True,obj=None,smooth=40):
    p=smoothprof(prof) if round_ else prof; me=mesh(name,*lathe(p,seg)); o=add(me,name,mat,col,smooth,obj); o.location=(xy[0]*MM,xy[1]*MM,z*MM); return o
def cyl_label(name,xy,r,z0,z1,mat,col,obj=None,a0=-180,a1=180,seg=128,z=0):
    n=max(8,int(seg*(a1-a0)/360)); V,Fc,UV=[],[],[]
    for i in range(n+1):
        a=rad(a0+(a1-a0)*i/n); V+=[(r*MM*math.cos(a),r*MM*math.sin(a),z0*MM),(r*MM*math.cos(a),r*MM*math.sin(a),z1*MM)]
    for i in range(n): Fc.append((2*i,2*i+2,2*i+3,2*i+1)); UV+=[(i/n,0),((i+1)/n,0),((i+1)/n,1),(i/n,1)]
    me=mesh(name,V,Fc); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',[c for p in UV for c in p]); o=add(me,name,mat,col,60,obj); o.location=(xy[0]*MM,xy[1]*MM,z*MM); return o
def box(name,c,s,mat,bevel=1.,seg=3,col='misc',rot=(0,0,0),obj=None,smooth=40):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=[v*MM for v in s],verts=bm.verts)
    if bevel: bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,min(s)*.49)*MM,segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=add(me,name,mat,col,smooth,obj); o.location=[v*MM for v in c]; o.rotation_euler=[rad(a) for a in rot]; return o
def prism(name,poly,z0,z1,mat,bevel=1.,seg=3,col='misc',obj=None,smooth=35,M4=None,vert_bevel=None):
    """extrude a 2D polygon (mm) z0..z1, edges rounded"""
    bm=bmesh.new(); vs=[bm.verts.new((x*MM,y*MM,z0*MM)) for x,y in poly]; f=bm.faces.new(vs); 
    if f.normal.z>0: f.normal_flip()
    bm.faces.ensure_lookup_table(); r=bmesh.ops.extrude_face_region(bm,geom=[f]); up=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)]; bmesh.ops.translate(bm,vec=(0,0,(z1-z0)*MM),verts=up); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bevel:
        E=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)<1e-9]; bmesh.ops.bevel(bm,geom=E,offset=bevel*MM,segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=add(me,name,mat,col,smooth,obj)
    if M4 is not None: o.matrix_world=M4
    return o
def rrect(x0,y0,x1,y1,r,n=8):
    P=[]
    for cx,cy,a in ((x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)): P+=[(cx+r*math.cos(rad(a+90*i/n)),cy+r*math.sin(rad(a+90*i/n))) for i in range(n+1)]
    return P
def sweep(name,path,sec,mat,col='misc',obj=None,up=(0,0,1),closed=False,scale=None,smooth=50,cap=True):
    """sweep a 2D section (mm; first axis = side, second = up) along 3D path points (mm). scale[i]=(sx,sy)"""
    P=[Vector(p)*MM for p in path]; n=len(P); m=len(sec); V=[]; Fc=[]; U=Vector(up)
    for i,p in enumerate(P):
        t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized() if not closed else (P[(i+1)%n]-P[i-1]).normalized(); s=t.cross(U); s=s.normalized() if s.length>1e-6 else Vector((1,0,0)); u=s.cross(t).normalized(); sx,sy=scale[i] if scale else (1,1)
        V+=[p+s*(a*MM*sx)+u*(b*MM*sy) for a,b in sec]
    for i in range(n-1+(1 if closed else 0)):
        for j in range(m): a=i*m+j; b=i*m+(j+1)%m; c=((i+1)%n)*m+(j+1)%m; d=((i+1)%n)*m+j; Fc.append((a,b,c,d))
    if cap and not closed: Fc+= [tuple(range(m-1,-1,-1)),tuple(range((n-1)*m,n*m))]
    me=mesh(name,V,Fc); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); return add(me,name,mat,col,smooth,obj)
def rsec(w,h,r,n=5): return rrect(-w/2,-h/2,w/2,h/2,r,n)
def catmull(P,k=10):
    P=[np.array(p,float) for p in P]; Q=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for t in np.linspace(0,1,k,endpoint=False): o.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    o.append(P[-1]); return [tuple(p) for p in o]
GAINS=json.load(open(R+'gains.json')) if os.path.exists(R+'gains.json') else {}
exec(open(R+'twin_room.py').read()); exec(open(R+'twin_items.py').read()); exec(open(R+'twin_light.py').read())
