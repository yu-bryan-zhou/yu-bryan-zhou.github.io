# ---------------- cooker, bottles, pans, eggs, cord
def wrap(name,poly,xy,r,az0,z0,th,mat,col,obj,bev=1.2,uvbox=None,step=3.):
    """flat rounded shape (mm, x = arc length, y = up) bent round a vertical cylinder"""
    bm=bmesh.new(); vs=[bm.verts.new((x,y,0)) for x,y in poly]; f=bm.faces.new(vs); rr=bmesh.ops.extrude_face_region(bm,geom=[f]); up=[v for v in rr['geom'] if isinstance(v,bmesh.types.BMVert)]; bmesh.ops.translate(bm,vec=(0,0,th),verts=up); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bev: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.verts[0].co.z>th-.01 and e.verts[1].co.z>th-.01],offset=bev,segments=3,profile=.5,affect='EDGES',clamp_overlap=True)
    xs=[p[0] for p in poly]
    for x in np.arange(min(xs)+step,max(xs),step): bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(x,0,0),plane_no=(1,0,0))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if uvbox:
        u=me.uv_layers.new(name='UVMap'); a,b,c,d=uvbox
        for lp in me.loops: v=me.vertices[lp.vertex_index].co; u.data[lp.index].uv=((v.x-a)/(b-a),(v.y-c)/(d-c))
    for v in me.vertices: a=rad(az0)+v.co.x/r; q=r+v.co.z; y=v.co.y; v.co=((xy[0]+q*math.cos(a))*MM,(xy[1]+q*math.sin(a))*MM,(z0+y)*MM)
    me.update(); return add(me,name,mat,col,35,obj)
def boolean(o,cut,op='DIFFERENCE'):
    m=o.modifiers.new('b','BOOLEAN'); m.object=cut; m.operation=op; m.solver='EXACT'; dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old=o.data; o.data=me; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=rad(38)); bpy.data.objects.remove(cut)
def post(o,T):
    bpy.context.view_layer.update(); o.matrix_world=T@o.matrix_world; bpy.context.view_layer.update()
def cooker():
    c=COOK['xy']; K='cooker'; B=M('lidplastic').set(color=(.0105,.0107,.0118),rough=.38,spec=.9,coat=.30,coatr=.30); n=B.noise(900,2,.5); B.bump(n.outputs['Fac'],.04,.0002); B=B.m; D=plain('cookblack',(.016,.016,.017),.36,spec=.45); DD=plain('cookdark',(.004,.004,.004),.8)
    S=M('cooksteel').set(color=(.60,.585,.56),metal=1.,rough=.25,aniso=.82,anisor=.25); n=S.noise(900,2,.5,stretch=(.01,.01,1)); S.l(S.ramp(n.outputs['Fac'],.225,.275,.3,.7),S.b.inputs['Roughness']); tg=S.add('ShaderNodeTangent',direction_type='RADIAL',axis='Z'); S.l(tg.outputs[0],S.b.inputs['Tangent']); S=S.m
    rev('ckbase',[(0,1),(104,1),(110,4),(112.5,10),(114,34),(114.4,40),(112,42.5)],D,c,0,K); rev('ckbody',[(113.4,40),(113.6,60),(113.6,170),(113.4,181)],S,c,0,K,160,False); rev('ckcollar',[(113.4,180),(116.6,180.4),(118.2,182),(118.6,184.5),(118.6,192.5),(117.8,194),(111,194.4),(108,192),(107,186)],D,c,0,K); rev('ckgap',[(107.5,186),(107.5,204)],DD,c,0,K)
    rev('cklid',[(104,201),(114.8,201),(117.4,202.6),(118,206),(117.6,214),(115.9,236),(115.2,239.4),(113.6,241.2),(99,249.4),(97.4,250),(96.2,249.4),(95.4,248.2),(60,251.6),(0,253)],B,c,0,K,160)
    T=lambda az:Matrix.Translation(Vector((c[0],c[1],0))*MM)@Matrix.Rotation(rad(az),4,'Z')
    # lid handle: thin band in the vertical plane az 97, on a raised spine
    az=97; o_=[(-93,243),(-84,250),(-74,259),(-66,267),(-57,277),(-49,284.5),(-40,291),(-29,296.5),(-16,300.6),(-2,303),(12,303.2),(25,301),(37,297),(48,291),(58,282.5),(66,272),(73,260),(80,250),(88,243)]
    op=np.array(catmull([(x,0,z) for x,z in o_],4)); m=len(op); d=np.gradient(op,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; nn=np.c_[-d[:,2],np.zeros(m),d[:,0]]; u=np.abs(np.linspace(-1,1,m)); th=6.5+9*u**5; wd=16.5+3.2*u**3; V=[];Fc=[]; q=16
    for i in range(m):
        p=op[i]; w=wd[i]; t_=th[i]; r1=min(3.0,t_*.42); sec=[]
        for (cx,cz,a0) in ((w-r1,-r1,0),(-(w-r1),-r1,90),(-(w-r1),-(t_-r1),180),(w-r1,-(t_-r1),270)):
            for e in (0,30,60,90): g=rad(a0+e); sec.append((cx+r1*math.cos(g),cz+r1*math.sin(g)))
        for a,b in sec: V.append(tuple((p+np.array([0,a,0])+nn[i]*b)*MM))
    for i in range(m-1):
        for j in range(q): Fc.append((i*q+j,i*q+(j+1)%q,(i+1)*q+(j+1)%q,(i+1)*q+j))
    me=mesh('ckarch',V,Fc); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); o=add(me,'ckarch',B,K,60,'cooker'); o.matrix_world=T(az)
    Y=lambda x,y0:y0*(1-.30*(x/100)**2)+0*x
    for sgn in (1,-1):
        for y0,w,h in ((20.5,2.2,2.6),(25.5,1.8,2.0)): o=sweep('ckridge%d%d'%(sgn,y0),[(x,sgn*(y0+4*math.cos(x/60)),250.8+2.4*(1-(x/100)**2)) for x in np.linspace(-95,92,44)],rsec(w,h,1.1,3),B,K); o.matrix_world=T(az)
    o=prism('ckspine',rrect(-86,-17,84,17,15,6),247,254.2,B,2,3,K,'cooker'); o.matrix_world=T(az)
    rl=M('lidlabel').set(rough=.35,coat=.2); tx=rl.tex('t_lid.png'); rl.l(tx.outputs['Color'],rl.b.inputs['Base Color']); rl.l(tx.outputs['Alpha'],rl.b.inputs['Alpha']); G=[(x,y) for x in np.linspace(14,94,21) for y in np.linspace(-74,74,37)]; zt=lambda r:np.interp(r,[0,60,95.4],[253,251.6,248.2])+.4
    me=mesh('cklabel',[(x*MM,y*MM,zt(math.hypot(x,y))*MM) for x,y in G],[(i*37+j,(i+1)*37+j,(i+1)*37+j+1,i*37+j+1) for i in range(20) for j in range(36)]); u=me.uv_layers.new(name='UVMap')
    for lp in me.loops: x,y=G[lp.vertex_index]; u.data[lp.index].uv=((x-14)/80,(y+74)/148)
    o=add(me,'cklabel',rl.m,K,60,'cooker'); o.location=(c[0]*MM,c[1]*MM,0)
    # steam valve and its housing
    vx,vy=c[0]-57,c[1]-34; o=prism('ckhouse',rrect(-38,-33,38,33,15,8),214,257,B,5,5,K,'cooker'); o.matrix_world=Matrix.Translation(Vector((c[0]-71,c[1]-43,0))*MM)@Matrix.Rotation(rad(31),4,'Z')
    rev('ckvalvebase',[(18.5,257),(18.5,261),(16,262.5),(12,262.5)],DD,(vx,vy),0,K); rev('ckvalve',[(9,258),(9,264),(17.4,264.4),(18,266.5),(16.2,292),(15.2,299),(12.6,302),(0,302.6)],B,(vx,vy),0,K); rev('ckfloat',[(5,257),(5,263),(0,264)],plain('floatm',(.03,.03,.032),.4),(c[0]-20,c[1]+48),0,K)
    # body lugs, front latch
    for a in (-109,71):
        o=prism('cklug%d'%a,[(108,-33),(124,-31),(142,-27),(158,-20),(167,-9),(167,9),(158,20),(142,27),(124,31),(108,33)],184,201,D,3,4,K,'cooker'); cut=box('c',(147,0,192),(8,30,60),D,2,2,K); post(cut,T(a)); o.matrix_world=T(a); bpy.context.view_layer.update(); boolean(o,cut)
    o=box('cklatch',(120,0,212),(17,49,12.5),D,1.6,3,K,obj='cooker'); post(o,T(-83))
    for a in (25,140): o=box('cklatch%d'%a,(116,0,206),(14,44,13),D,2.6,3,K,obj='cooker'); post(o,T(a))
    # control panel: 122 x 124 mm, az -60.5..-1, z 53..177
    P=M('cookpanel').set(rough=.34,coat=.25,coatr=.12); a=P.tex('t_cook.png'); b=P.tex('t_cook_e.png'); m_=P.tex('t_cook_m.png','Non-Color'); g=P.add('ShaderNodeGamma'); g.inputs[1].default_value=1.0; P.l(a.outputs['Color'],P.b.inputs['Base Color']); P.l(b.outputs['Color'],P.b.inputs['Emission Color']); P.b.inputs['Emission Strength'].default_value=4.; mm=P.add('ShaderNodeMath',operation='MULTIPLY'); mm.inputs[1].default_value=.55; P.l(m_.outputs['Color'],mm.inputs[0]); P.l(mm.outputs[0],P.b.inputs['Metallic'])
    wrap('ckpanel',rrect(-61,-62,61,62,25,10),c,113.6,-30.8,115,4.6,P.m,K,'cooker',2.4,(-61,61,-62,62))
def bottle(n,glassmat=None,fill=None,fmat=None,capm=None,label=None,extra=None,seg=96):
    o=OBJ[n]; xy=o['xy']; P=o['prof']
    if glassmat:
        p=smoothprof(P); inner=[(max(r-2.1,.01),z) for r,z in p if z>4]; inner=[(0,4.2),(inner[0][0]-1.5,4.2)]+inner; me=mesh(n+'_g',*lathe(p+[(q[0],q[1]) for q in inner[::-1]],seg)); g=add(me,n+'_g',glassmat,'bottles',40,n); g.location=(xy[0]*MM,xy[1]*MM,0)
        if fill: q=[(r-.12,z) for r,z in inner[1:] if z<fill]; rtop=np.interp(fill,[z for r,z in inner[1:]],[r for r,z in inner[1:]]); q=[(0,4.35)]+q+[(rtop-.12,fill),(0,fill)]; me=mesh(n+'_f',*lathe(q,seg)); f=add(me,n+'_f',fmat,'bottles',40,n); f.location=g.location
    if capm: rev(n+'_c',o['cap'],capm,xy,0,'bottles',obj=n)
    if label: z0,z1,r=o['label']; cyl_label(n+'_l',xy,r,z0,z1,label,'bottles',n)
def bottles():
    CG=glass('clear',(.985,.99,.985)); blk=plain('capblack',(.013,.013,.014),.32,spec=.5,coat=.1)
    bottle('soy',CG,112,liquid('soyl',(.34,.075,.018)),plain('capwhite',(.80,.79,.76),.35,coat=.1),labelm('l_soy','soy.png'))
    bottle('redjar',CG,60,plain('chili',(.045,.022,.012),.3,coat=.6,bump=.6,bs=260),None,labelm('l_red','redjar.png')); rl=M('redlid').set(rough=.24,coat=.5,coatr=.06); t=rl.tex('t_redlid.png'); rl.l(t.outputs['Color'],rl.b.inputs['Base Color']); red=plain('redcap',(.62,.004,.006),.24,coat=.5); rev('redjar_c',OBJ['redjar']['cap'],red,OBJ['redjar']['xy'],0,'bottles',obj='redjar')
    n=64; me=mesh('redtop',[(36.5*MM*math.cos(2*math.pi*i/n),36.5*MM*math.sin(2*math.pi*i/n),86.05*MM) for i in range(n)],[tuple(range(n))]); u=me.uv_layers.new(name='UVMap')
    for lp in me.loops: v=me.vertices[lp.vertex_index].co; u.data[lp.index].uv=(.5+v.x/.088,.5+v.y/.088)
    o=add(me,'redtop',rl.m,'bottles',None,'redjar'); o.location=(OBJ['redjar']['xy'][0]*MM,OBJ['redjar']['xy'][1]*MM,0)
    bottle('bbq',CG,78,plain('bbqp',(.42,.22,.07),.8),plain('bbqcap',(.36,.020,.022),.30,coat=.4),labelm('l_bbq','bbq.png'))
    bottle('teal',CG,74,plain('tealp',(.55,.17,.015),.85),None,labelm('l_teal','teal.png')); rev('teal_c',OBJ['teal']['cap'],plain('tealcap',(.02,.52,.40),.30,coat=.35),OBJ['teal']['xy'],0,'bottles',14,False,obj='teal',smooth=12)
    bottle('oil',CG,192,liquid('oill',(.80,.70,.05),ior=1.46),plain('oilcap',(.018,.026,.022),.38,coat=.1),None); cyl_label('oil_l2',OBJ['oil']['xy'],33.7,58,116,labelm('l_oil','oil.png'),'bottles','oil',-62,20)
    bottle('gold',CG,96,liquid('goldl',(.75,.18,.03)),plain('goldcap',(.62,.40,.10),.33,.25,coat=.3),None); cyl_label('gold_l2',OBJ['gold']['xy'],33.95,92,128,plain('goldlab',(.66,.33,.04),.4),'bottles','gold',-150,40); cyl_label('gold_l3',OBJ['gold']['xy'],33.95,34,92,plain('goldlab2',(.60,.028,.022),.4),'bottles','gold',-150,40)
    bottle('mill',CG,80,plain('peppercorn',(.05,.035,.025),.7),None,labelm('l_mill','mill.png',gain=1.)); rev('mill_c',[(r,z) for r,z in OBJ['mill']['cap']],glass('millcap',(.985,.985,.98),.015,1.40),OBJ['mill']['xy'],0,'bottles',obj='mill')
    for z in (91,97,103,109,115): rev('mill_r%d'%z,[(22.4,z-1),(23.4,z),(22.4,z+1)],glass('millcap',(.985,.985,.98),.015,1.40),OBJ['mill']['xy'],0,'bottles',obj='mill')
    rev('mill_core',[(0,86),(20,86),(20,88.5),(9,89.5),(7.5,96),(7.5,112),(0,113)],glass('millcore',(.95,.95,.94),.12,1.4),OBJ['mill']['xy'],0,'bottles',obj='mill')
    bottle('pepper',plain('peppertin',(.62,.50,.44),.4),None,None,blk,labelm('l_pep','pepper.png'))
    bottle('green',glass('greenglass',(.16,.86,.20)),84,liquid('greenl',(.20,.80,.25)),plain('capred',(.60,.006,.010),.30,coat=.3),None); cyl_label('green_l2',OBJ['green']['xy'],32.15,16,82,plain('greenlab',(.72,.62,.42),.45),'bottles','green',-140,40)
    o=OBJ['salt']; rev('salt_b',o['prof'],plain('saltpaper',(.03,.035,.10),.5),o['xy'],0,'bottles',obj='salt'); cyl_label('salt_l',o['xy'],44.35,2,133,labelm('l_salt','salt.png'),'bottles','salt'); W=plain('saltlid',(.72,.67,.57),.5); rev('salt_c',o['cap'],W,o['xy'],0,'bottles',obj='salt'); s=steel('spoutm',(.75,.73,.70),.2); q=box('salt_t',(o['xy'][0]-24,o['xy'][1]+4,155),(1.2,17,24),s,.5,2,'bottles',(0,-24,35),obj='salt')
    # olive oil: rounded square bottle; its printed face from the film
    def sq(xy,w,d,yaw,rows,seg=96,e=.30):
        a=np.linspace(0,2*np.pi,seg,endpoint=False); c_,s_=np.cos(a),np.sin(a); u=np.sign(c_)*np.abs(c_)**e; v=np.sign(s_)*np.abs(s_)**e; V,Fc=[],[]
        for (k,z,rd) in rows: X=(1-rd)*np.c_[u*w/2*k,v*d/2*k]+rd*np.c_[c_*w/2*k,s_*w/2*k]; V+=[(x*MM,y*MM,z*MM) for x,y in X]
        n=len(rows)
        for i in range(n-1):
            for j in range(seg): q=(j+1)%seg; Fc.append((i*seg+j,i*seg+q,(i+1)*seg+q,(i+1)*seg+j))
        Fc+=[tuple(range(seg-1,-1,-1)),tuple(range((n-1)*seg,n*seg))]; return V,Fc
    def place(me,n,m,xy,yaw,ob,sm=40): o=add(me,n,m,'bottles',sm,ob); o.location=(xy[0]*MM,xy[1]*MM,0); o.rotation_euler=(0,0,rad(yaw)); return o
    ov=OLIVE; rows=[(.86,0,0),(.97,1.5,0),(1,5,0),(1,154,0),(.97,162,.05),(.86,170,.2),(.68,177,.5),(.50,182,.85),(.42,187,1),(.40,192,1),(.40,199,1)]; gg=M('olglass').set(color=(.16,.80,.10),rough=.015,trans=1.,ior=1.12,coat=1.,coatr=.02); place(mesh('olive_g',*sq(ov['xy'],ov['w'],ov['d'],ov['yaw'],rows)),'olive_g',gg.m,ov['xy'],ov['yaw'],'olive')
    og=M('oilcore').set(color=(.09,.52,.03),rough=.35,trans=0.); tr=og.add('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.45,.95,.30,1); tl=og.add('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.16,.80,.05,1); m1=og.add('ShaderNodeMixShader'); m1.inputs[0].default_value=.45; og.l(tl.outputs[0],m1.inputs[1]); og.l(tr.outputs[0],m1.inputs[2]); og.l(m1.outputs[0],og.n['Material Output'].inputs['Surface']); core=[(k-.07,z+3 if i==0 else z,r) for i,(k,z,r) in enumerate(rows[:7])]; place(mesh('olive_f',*sq(ov['xy'],ov['w'],ov['d'],ov['yaw'],core)),'olive_f',og.m,ov['xy'],ov['yaw'],'olive')
    rev('olive_c',[(14.4,190),(15.2,191.5),(15.2,195),(14.6,196),(15.4,197),(15.4,201),(14.8,202),(15.6,203),(15.6,218.5),(14.4,221),(0,221)],blk,ov['xy'],0,'bottles',obj='olive')
    def facesheet(name,w,h,z0,m,off,xy,yaw,face,ob,rows=1,crop=(0,0,1,1),lat=0,e=.42,W=74.,N=28):
        V=[];Fc=[];uvs=[]; a,b,c,d=crop; g=off-W/2
        for i in range(N+1):
            u=i/N; y=-w/2+w*u+lat; k=min(abs(y)/(W/2),.9995); x=W/2*(1-k**(2/e))**(e/2)+g
            for z,v in ((z0,b),(z0+h,d)): V.append((x*MM,y*MM,z*MM)); uvs.append((a+(c-a)*u,v))
        for i in range(N): Fc.append((2*i,2*i+2,2*i+3,2*i+1))
        me=mesh(name,V,Fc); q=me.uv_layers.new(name='UVMap')
        for lp in me.loops: q.data[lp.index].uv=uvs[lp.vertex_index]
        o=add(me,name,m,'bottles',60,ob); o.location=(xy[0]*MM,xy[1]*MM,0); o.rotation_euler=(0,0,rad(yaw+{0:0,1:90,2:180,3:270}[face])); return o
    facesheet('olive_l',ov['w']*.93,132,14,labelm('l_olive','olive.png'),ov['d']/2+.35,ov['xy'],ov['yaw'],3,'olive',crop=(.035,(14-8)/142,.965,(146-8)/142),e=.30,W=ov['w'])
    for f in (0,2): facesheet('olive_s%d'%f,ov['d']*.86,84,26,plain('olgreen',(.16,.50,.03),.4),ov['w']/2+.35,ov['xy'],ov['yaw'],f,'olive',e=.30,W=ov['d'])
    # cooking-wine bottle: rounded square, two paper labels
    sx=SAUCE['xy']; rows=[(.84,0,0),(.97,2,0),(1,6,0),(1,172,0),(.97,186,.1),(.86,200,.35),(.66,213,.7),(.46,224,1),(.36,232,1),(.345,240,1)]; sh=[(k*1-.055,z+4 if i==0 else z,r) for i,(k,z,r) in enumerate(rows)]
    V,Fc=sq(sx,74,74,-5,rows,e=.42); V2,F2=sq(sx,74,74,-5,sh,e=.42); n=len(V); seg=96; Fc=Fc[:-1]; F2=F2[:-1]; Fc+=[tuple(v+n for v in f[::-1]) for f in F2]; b=(len(rows)-1)*seg; Fc+=[(b+j,b+(j+1)%seg,n+b+(j+1)%seg,n+b+j) for j in range(seg)]; place(mesh('sauce_g',V+V2,Fc),'sauce_g',CG,sx,-5,'sauce'); fl=[(k-.058,z+4.2 if i==0 else z,r) for i,(k,z,r) in enumerate(rows[:3])]+[(1-.058,90,0)]; place(mesh('sauce_f',*sq(sx,74,74,-5,fl,e=.42)),'sauce_f',liquid('saucel',(.11,.010,.006)),sx,-5,'sauce')
    rev('sauce_c',[(12.8,234),(14.6,235),(14.6,238),(14.1,239),(14.6,240),(14.6,252),(15.2,253),(15.2,259.5),(14,261.4),(0,261.4)],plain('saucecap',(.50,.10,.05),.32,.2,coat=.3),sx,0,'bottles',obj='sauce'); rev('sauce_cr',[(14.72,240),(14.72,251)],plain('saucegold',(.70,.48,.20),.35,.4),sx,0,'bottles',obj='sauce',round_=False)
    facesheet('sauce_l0',56,92,62,labelm('l_s0','sauce0.png'),37.3,sx,-5,0,'sauce',crop=(.08,(62-20)/155,.70,(146-20)/155)); facesheet('sauce_l0b',56,92,62,plain('labback',(.70,.66,.58),.6),37.0,sx,-5,0,'sauce'); facesheet('sauce_l2',58,96,60,plain('labback',(.70,.66,.58),.6),37.3,sx,-5,2,'sauce'); facesheet('sauce_l3',18.5,129,33,labelm('l_s3','sauce3.png'),37.3,sx,-5,3,'sauce',crop=(.06,.095,.30,.93),lat=-22.5)
@cached
def cream(): return M('creamcoat').set(color=(.74,.64,.44),rough=.38,coat=.20,coatr=.16,spec=.45).m
@cached
def creamin(): return M('creamin').set(color=(.79,.66,.38),rough=.44,coat=.12,coatr=.22,spec=.35).m
PIN=[(0,4.5),(108,4.5),(117,6.6),(127,14),(137,30),(145,48),(151,66),(155,82),(156.6,90)]
def pot(name,outer,inner,xy,z,spouts,h0,amp,col,obj,m_out,m_in,sig=9.):
    """outer and inner walls as one mesh, rim rounded, pour spouts pulled outwards"""
    po=smoothprof(outer); pi=smoothprof(inner); seg=256; V,Fc=lathe(po+pi[::-1],seg); V=np.array(V)
    r=np.hypot(V[:,0],V[:,1]); a=np.degrees(np.arctan2(V[:,1],V[:,0])); zz=V[:,2]/MM
    for s,sa in spouts: d=(a-s+180)%360-180; w=np.exp(-.5*(np.abs(d)/sig)**1.7)*np.clip((zz-h0)/(outer[-1][1]-h0),0,1)**1.6; k=1+w*sa/np.maximum(r/MM,1); V[:,0]*=k; V[:,1]*=k; V[:,2]-=w*1.6*MM
    me=mesh(name,V,Fc); me.materials.append(m_out); me.materials.append(m_in); nf=len(po)-1; idx=np.zeros(len(me.polygons),int)
    for p in me.polygons: 
        c=p.center; R=math.hypot(c.x,c.y); p.material_index=1 if p.normal.x*c.x+p.normal.y*c.y<-1e-9 or (p.normal.z>.5 and R<.12) else 0
    o=add(me,name,None,col,50,obj); o.location=(xy[0]*MM,xy[1]*MM,z*MM); return o
def handle(xy,z,az,rin,path,col,obj,ww=41,bw=52,scale=None,slot=(0,0),top=0.,flare=(100,80,64,56),bh=20):
    T=Matrix.Translation(Vector((xy[0],xy[1],z))*MM)@Matrix.Rotation(rad(az),4,'Z'); cr=cream(); W=wood('beech%s'%obj,ax='X'); p=[np.array(q) for q in catmull(path,8)]; t0=(p[1]-p[0])/np.linalg.norm(p[1]-p[0]); x0=p[0]
    front=[x0+t0*d for d in (0,1.2,3.2,6.,9.)]; k=next(i for i,q in enumerate(p) if q[0]>front[-1][0]+2); P=front+p[k:]; m=len(P); L=np.r_[0,np.cumsum([np.linalg.norm(P[i+1]-P[i]) for i in range(m-1)])]; u=L/L[-1]; s=np.interp(u,*zip(*scale)); sc=[(q*ww/33,.9+.1*q) for q in s]
    for i,f in enumerate((.56,.78,.92,.985,1.)): sc[i]=(sc[i][0]*f,sc[i][1])
    sc[-1]=(sc[-1][0]*.72,.62); sc[-2]=(sc[-2][0]*.90,.88); sc[-3]=(sc[-3][0]*.98,.98)
    o=sweep(obj+'_wood',[tuple(q) for q in P],rsec(33,21,4.2,5),W,col,obj,scale=sc,smooth=50)
    if slot[0]:
        q=np.array([np.interp(slot[0],u,[r[j] for r in P]) for j in range(3)]); q2=np.array([np.interp(slot[1],u,[r[j] for r in P]) for j in range(3)]); c=(q+q2)/2; l=np.linalg.norm(q2-q); cut=prism('cut',rrect(-l/2,-6.5,l/2,6.5,6.4,8),-60,60,W,0,1,col); t=(q2-q)/l; cut.matrix_world=Matrix.Translation(Vector(c)*MM)@Matrix.Rotation(-math.asin(t[2]),4,'Y'); bpy.context.view_layer.update(); boolean(o,cut)
    o.matrix_world=T; hh=10.5*sc[4][1]; ztop=lambda x:(x0+t0*(x-x0[0])/t0[0])[2]+hh-.7; e=x0[0]+15; X=[rin,rin+4,rin+8,rin+12,(rin+10+e)/2,e-.8,e]; Wd=[flare[0],flare[1],flare[2],flare[3],bw+1.2,bw,bw-1.6]; zt=[top,top,top+(min(ztop(X[2]),top)-top)*.5,min(ztop(X[3]),top+.6),ztop(X[4]),ztop(X[5]),ztop(e)]
    b=sweep(obj+'_bracket',[(x,0,q-bh/2) for x,q in zip(X,zt)],rsec(1,1,.10,4),cr,col,obj,scale=[(w,bh) for w in Wd]); b.matrix_world=T
def pans():
    x,y=PAN['xy']; out=[(0,0),(106,0),(112,1.2),(121,5),(133,16),(143,32),(151,50),(156.4,66),(159.2,77),(160.0,80.4),(160.2,82.2),(159.3,82.8),(159.4,83.4),(161.2,84.0),(162.4,85.2),(162.9,87),(162.9,90),(162.2,91.4),(160.8,92)]; o=pot('pan',out,PIN[:-2]+[(153.4,82),(154.6,88.5),(155.4,91.2),(156.4,91.9)],(x,y),PAN['z0'],((79,6.5),(-101,10.)),52,1.,'pan','pan',cream(),creamin(),7.5)
    handle((x,y),PAN['z0'],-10,156.2,[(172,0,81.5),(186,0,84),(206,0,93),(232,0,106),(264,0,117),(300,0,121),(334,0,119)],'pan','pan',43,55,[(0,1.),(.12,.98),(.35,.80),(.6,.82),(1,.88)],(.80,.90),91.6,(78,71,64,58),18)
    eggs()
    # saucepan with glass lid
    x,y=SAUCEPAN['xy']; z=SAUCEPAN['z0']; out=[(0,0),(86,0),(92,1.5),(97,6),(100,16),(102.4,44),(104.6,80),(105.4,88),(107.4,89.6),(108.4,92),(108.2,97),(107,98.6),(105.6,99)]; inn=[(0,4),(84,4),(92,7),(96,17),(98.6,44),(100.8,80),(102.4,94),(104,98.6)]; pot('sp',out,inn,(x,y),z,((-42,9.),(138,9.)),58,1.,'saucepan','saucepan',cream(),creamin(),8.)
    handle((x,y),z,43,104.6,[(124,0,89.5),(138,0,95),(157,0,110),(176,0,124),(196,0,134),(224,0,142),(256,0,145),(288,0,143)],'saucepan','saucepan',41,52,[(0,1.),(.12,.98),(.35,.80),(.6,.82),(1,.90)],(.80,.885),98.6,(70,64,58,54),17)
    L=M('lidglass').set(color=(1.,.985,.96),rough=.06,trans=1.,ior=1.2); v=L.add('ShaderNodeTexVoronoi',feature='SMOOTH_F1'); v.inputs['Scale'].default_value=330; c=L.add('ShaderNodeTexCoord'); L.l(c.outputs['Object'],v.inputs['Vector']); n=L.noise(28,3,.5); mu=L.add('ShaderNodeMath',operation='MULTIPLY'); L.l(L.ramp(v.outputs['Distance'],1,0,.05,.42),mu.inputs[0]); L.l(L.ramp(n.outputs['Fac'],0,1,.42,.62),mu.inputs[1]); L.bump(mu.outputs[0],.32,.0006); L.l(L.ramp(n.outputs['Fac'],.04,.20,.35,.65),L.b.inputs['Roughness']); L=L.m
    dome=[(103.6,101),(99,105),(90,110.5),(74,117),(52,122.6),(28,126),(0,127)]; rev('splid',dome+[(r*.985,q-2.4) for r,q in dome[::-1]],L,(x,y),z,'saucepan',128,obj='saucepan'); st=steel('lidrim',(.80,.78,.75),.12); o=sweep('splidrim',[(x+103.8*math.cos(a),y+103.8*math.sin(a),z+100.6) for a in np.linspace(0,2*math.pi,128,endpoint=False)],rsec(4.6,5.4,1.8,3),st,'saucepan','saucepan',closed=True)
    rev('spsoup',[(0,86),(60,86.6),(97,85)],M('soup').set(color=(.62,.35,.125),rough=.30,coat=.5,coatr=.05).m,(x,y),z,'saucepan',obj='saucepan'); W=wood('beechknob',ax='X'); rev('spknob',[(0,126),(29,125),(31,127),(30.4,131),(26,135.5),(22,137),(0,137.4)],W,(x,y),z,'saucepan',obj='saucepan')
    k=prism('spgrip',rrect(-24,0,24,46,9,8),-8.5,8.5,W,3,4,'saucepan','saucepan'); cut=prism('c',rrect(-15,16,15,32,7,8),-30,30,W,0,1,'saucepan'); bpy.context.view_layer.update(); boolean(k,cut); k.matrix_world=Matrix.Translation(Vector((x,y,z+136))*MM)@Matrix.Rotation(rad(-62),4,'Z')@Matrix.Rotation(rad(90),4,'X')
    try:
        cu=bpy.data.curves.new('carote','FONT'); cu.body='carote'; cu.size=.021; cu.extrude=.0001; cu.align_x='CENTER'; cu.align_y='CENTER'; t=bpy.data.objects.new('carote',cu); coll('saucepan').objects.link(t); t.data.materials.append(plain('whiteprint',(.9,.9,.9),.4)); a=rad(-8); R_=72; t['part']='saucepan'; n=Vector((.26*math.cos(a),.26*math.sin(a),1)).normalized(); yv=Vector((-math.cos(a+rad(0)),-math.sin(a),.26)).normalized(); xv=yv.cross(n).normalized(); t.matrix_world=Matrix.Translation(Vector((x+R_*math.cos(a),y+R_*math.sin(a),z+118.6))*MM)@Matrix((xv,yv,n)).transposed().to_4x4()
    except Exception as e: print('text',e)
def flecks():
    rng=np.random.default_rng(5); P=np.load(R+'tex/egg_poly4.npy'); br=plain('burnt',(.46,.19,.045),.55); a=np.degrees(np.arctan2(P[:,1],P[:,0])); V,Fc=[],[]
    for i in range(95):
        t=rng.choice([rng.uniform(140,184),rng.uniform(150,172),rng.uniform(120,200)],p=[.45,.4,.15]); k=np.argmin(np.abs((a-t+180)%360-180)); r=np.hypot(*P[k])+abs(rng.normal(0,1.8))+.6; r=min(r,140); z=np.interp(r,[p[0] for p in PIN],[p[1] for p in PIN]); s=rng.gamma(2.0,.34)+.22; e=rng.uniform(.5,1.); w=rng.uniform(0,3.14); c=np.array([r*math.cos(rad(t)),r*math.sin(rad(t)),z+.12]); rr=np.array([math.cos(rad(t)),math.sin(rad(t)),0]); sl=np.interp(r,[108,117,127,137,145],[0,.35,1.1,1.9,2.6]); g=np.array([rr[0],rr[1],sl]); g/=np.linalg.norm(g); h=np.array([-rr[1],rr[0],0]); nn=np.cross(g,h); b=len(V); n=9
        V.append(tuple((c+nn*.35*np.sign(nn[2]))*MM))
        for q in range(n): f=2*math.pi*q/n; rad_=s*rng.uniform(.7,1.2); V.append(tuple((c+g*(rad_*math.cos(f)*math.cos(w)-e*rad_*math.sin(f)*math.sin(w))+h*(rad_*math.cos(f)*math.sin(w)+e*rad_*math.sin(f)*math.cos(w)))*MM))
        Fc+=[(b,b+1+q,b+1+(q+1)%n) for q in range(n)]
    o=add(mesh('flecks',V,Fc),'flecks',br,'pan',60,'eggs'); o.location=(PAN['xy'][0]*MM,PAN['xy'][1]*MM,PAN['z0']*MM)
def eggs():
    flecks()
    P=np.load(R+'tex/egg_poly4.npy'); h=np.array(bpy.data.images.load(R+'tex/t_egg_h.png').pixels[:],dtype=np.float32).reshape(1680,1680,4)[...,0]; st=.8; g=np.arange(-132,132+st,st); X,Y=np.meshgrid(g,g); from mathutils import geometry
    a,b=P,np.roll(P,-1,0); Q=np.stack([X.ravel(),Y.ravel()],1); d2=np.full(len(Q),1e9); ins=np.zeros(len(Q),bool)
    for p,q in zip(a,b):
        e=q-p; t=np.clip(((Q-p)@e)/(e@e),0,1); d2=np.minimum(d2,((Q-p-t[:,None]*e)**2).sum(1)); c=((p[1]>Q[:,1])!=(q[1]>Q[:,1])); 
        with np.errstate(divide='ignore',invalid='ignore'): ins^=c&(Q[:,0]<(q[0]-p[0])*(Q[:,1]-p[1])/(q[1]-p[1]+1e-12)+p[0])
    d=np.sqrt(d2)*np.where(ins,1,-1); r=np.hypot(Q[:,0],Q[:,1]); fl=np.interp(r,[p[0] for p in PIN],[p[1] for p in PIN]); ii=np.clip(((Q[:,1]+140)*6).astype(int),0,1679); jj=np.clip(((Q[:,0]+140)*6).astype(int),0,1679); H=h[ii,jj]-.5; und=np.sin(Q[:,0]*.055+1)*np.cos(Q[:,1]*.047)*.5
    z=fl+.05+4.6*(1-np.exp(-np.clip(d,0,None)/3.0))+(H*.7+und*1.3)*np.clip(d/6,0,1); keep=d>-.01; idx=-np.ones(len(Q),int); idx[keep]=np.arange(keep.sum()); n=len(g); V=np.c_[Q,z][keep]*MM; Fc=[]
    I=idx.reshape(n,n)
    for i in range(n-1):
        for j in range(n-1):
            q=(I[i,j],I[i,j+1],I[i+1,j+1],I[i+1,j])
            if min(q)>=0: Fc.append(q)
    me=mesh('egg',V,Fc); u=me.uv_layers.new(name='UVMap'); vi=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); uv=np.c_[(V[vi,0]/MM+140)/280,(V[vi,1]/MM+140)/280]; u.data.foreach_set('uv',uv.ravel())
    m=M('eggm').set(rough=.45,sss=.06,ssss=.003,sssr=(1.,.5,.1),coat=.62,coatr=.045,spec=.12); t=m.tex('t_egg.png'); hs=m.add('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=1.12; hs.inputs['Value'].default_value=1.12; m.l(t.outputs['Color'],hs.inputs['Color']); m.l(hs.outputs[0],m.b.inputs['Base Color']); th=m.tex('t_egg_h2.png','Non-Color'); nz=m.noise(60,2,.45); mx=m.add('ShaderNodeMath',operation='MULTIPLY_ADD'); m.l(nz.outputs['Fac'],mx.inputs[0]); mx.inputs[1].default_value=2.4; tm=m.add('ShaderNodeMath',operation='MULTIPLY'); m.l(th.outputs['Color'],tm.inputs[0]); tm.inputs[1].default_value=.42; m.l(tm.outputs[0],mx.inputs[2]); bn=m.bump(mx.outputs[0],.30,.0016); m.l(bn,m.b.inputs['Coat Normal'])
    o=add(me,'egg',m.m,'pan',60,'eggs'); o.location=(PAN['xy'][0]*MM,PAN['xy'][1]*MM,PAN['z0']*MM)
def cord():
    K=plain('cordblk',(.012,.012,.012),.42); box('plug',(18,-384,206),(24,19,26),K,4,4,'room',(0,0,0),obj='plug'); box('plug2',(35,-380,206),(16,14,16),K,4,4,'room',(0,0,12),obj='plug')
    p=catmull([(40,-378,205),(56,-368,203),(70,-352,196),(78,-330,176),(80,-306,146),(76,-280,112),(70,-256,82),(72,-232,62),(86,-214,54),(104,-204,50)],10); sweep('cord',p,[(3.3*math.cos(a),3.3*math.sin(a)) for a in np.linspace(0,2*math.pi,14,endpoint=False)],K,'room','plug',smooth=80)
    q=[np.array(v,float) for v in ((64,-369,233),(90,-331,223),(66,-344,175),(63,-390,207))]; V=[];Fc=[];UV=[]; n=12
    for i in range(n+1):
        for j in range(n+1): s,t=i/n,j/n; V.append(((1-s)*(1-t)*q[0]+s*(1-t)*q[1]+s*t*q[2]+(1-s)*t*q[3]+np.array([1,.3,.3])*5*math.sin(math.pi*t))*MM)
    for i in range(n):
        for j in range(n): Fc.append((i*(n+1)+j,(i+1)*(n+1)+j,(i+1)*(n+1)+j+1,i*(n+1)+j+1)); UV+=[(i/n,1-j/n),((i+1)/n,1-j/n),((i+1)/n,1-(j+1)/n),(i/n,1-(j+1)/n)]
    me=mesh('tag',V,Fc); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',[c for a in UV for c in a]); o=add(me,'tag',labelm('l_tag','t_tag.png',.5),'room',70,'plug'); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.0003
