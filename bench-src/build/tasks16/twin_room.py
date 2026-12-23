# ---------------- room: walls, tiles, counter, stove
def tilemat():
    m=M('tile').set(color=(.83,.825,.81),rough=.10,coat=.5,coatr=.03); n=m.noise(11,2,.5); m.bump(n.outputs['Fac'],.16,.0016); return m.m
def walls():
    rng=np.random.default_rng(4); T=tilemat(); G=plain('grout',(.60,.585,.56),.85,bump=.15,bs=900); p=WALL['pitch']; h=WALL['row']; g=1.2; NZ=int(os.environ.get('WALLROWS','8'))
    bm=bmesh.new()
    def tile(orig,u,n,s0,s1,z0,z1):
        w,hh=s1-s0-g,z1-z0-g; b=bmesh.ops.create_cube(bm,size=1)['verts']; bmesh.ops.scale(bm,vec=(w*MM,8*MM,hh*MM),verts=b); E=list({e for v in b for e in v.link_edges}); r=bmesh.ops.bevel(bm,geom=E,offset=3.4*MM,segments=5,profile=.55,affect='EDGES',clamp_overlap=True)
        vs=list({v for f in r['faces'] for v in f.verts}|{v for v in b if v.is_valid}); a,c=rng.normal(0,rad(.10),2); Rm=Matrix((Vector(u),Vector(n),Vector((0,0,1)))).transposed(); M4=Matrix.Translation(Vector(orig)*MM+Vector(u)*((s0+s1)/2*MM)+Vector((0,0,(z0+z1)/2*MM))+Vector(n)*(-4*MM+rng.normal(0,.12)*MM))@(Rm@Matrix.Rotation(a,3,'X')@Matrix.Rotation(c,3,'Z')).to_4x4(); bmesh.ops.transform(bm,matrix=M4,verts=vs)
    yr,yl=WALL['yaw_r'],WALL['yaw_l']; uR=(math.cos(yr),-math.sin(yr),0); nR=(-math.sin(yr)*-1*-1,-math.cos(yr),0); nR=(uR[1],-uR[0],0); uL=(math.sin(yl),-math.cos(yl),0); nL=(-uL[1],uL[0],0)
    jr=[0,118.8,374.9,630.9,778]; jl=[0,208.2,464.2,720.3,976.3,1232.3,1262]
    for k in range(NZ):
        for a,b in zip(jr[:-1],jr[1:]): tile((0,0,0),uR,nR,a,b,k*h,(k+1)*h)
        for a,b in zip(jl[:-1],jl[1:]): tile((0,0,0),uL,nL,a,b,k*h,(k+1)*h)
    me=bpy.data.meshes.new('tiles'); bm.to_mesh(me); bm.free(); add(me,'tiles',T,'room',35,'wall')
    top=NZ*h; core=plain('core',(.40,.41,.43),.9)
    for nm,u,n,L in (('wallR',uR,nR,778),('wallL',uL,nL,1262)):
        c=Vector(u)*(L/2)+Vector(n)*(-1.4-30); o=box(nm,(c.x,c.y,top/2-85),(L if nm=='wallR' else L,60,top+170),G,0,col='room',obj='wall'); o.rotation_euler=(0,0,math.atan2(u[1],u[0]))
        # neat cut faces
        o=box(nm+'cap',(c.x-n[0]*0,c.y,top+1.2),(L,60,2.4),core,0,col='room',obj='wall'); o.rotation_euler=(0,0,math.atan2(u[1],u[0]))
    box('cornerpost',(-32,32,top/2-85),(62,62,top+170+4.8),G,0,col='room',obj='wall')
    return uR,nR,uL,nL
def wframe(orig,u,n): return Matrix.Translation(Vector(orig)*MM)@Matrix((Vector(u),Vector((0,0,1)),Vector(n))).transposed().to_4x4()
def plate(name,orig,u,n,s,z,w,h,kind):
    """wall plate in wall coordinates: local x = u, y = up, z = out"""
    W=plain('plate',(.80,.79,.76),.28,coat=.2); D=plain('slot',(.02,.02,.02),.6); F=wframe(orig,u,n)@Matrix.Translation((s*MM,z*MM,0)); o=prism(name,rrect(-w/2,-h/2,w/2,h/2,4),0,5.5,W,2.2,4,'room','outlet'); o.matrix_world=F
    def sub(nm,poly,z0,z1,m,b=.4): q=prism(name+nm,poly,z0,z1,m,b,2,'room','outlet'); q.matrix_world=F
    def screw(x,y): sub('sc%d%d'%(x,y),[(x+2.9*math.cos(a),y+2.9*math.sin(a)) for a in np.linspace(0,2*math.pi,20,endpoint=False)],5.2,6.3,W); sub('ss%d%d'%(x,y),rrect(x-.4,y-2.2,x+.4,y+2.2,.2,2),6.2,6.36,D,0)
    def decor(x):
        sub('gap%d'%x,rrect(x-17.3,-34,x+17.3,34,2),5.3,5.62,D,0); sub('in%d'%x,rrect(x-16.7,-33.4,x+16.7,33.4,1.8),4,7.2,W,.5)
        for y in (17,-17):
            for q,hh in ((-6.4,8),(6.4,6.6)): sub('sl%d%d%d'%(x,y,q),rrect(x+q-1.1,y+1-hh/2,x+q+1.1,y+1+hh/2,.2,2),7.1,7.28,D,0)
            sub('gr%d%d'%(x,y),[(x+2.6*math.cos(a),y-8.4+2.6*math.sin(a)) for a in np.linspace(0,2*math.pi,16,endpoint=False)],7.1,7.28,D,0)
    if kind=='outlet': decor(0); screw(0,48.5); screw(0,-48.5)
    if kind=='blank': screw(0,48.5); screw(0,-48.5)
    if kind=='double':
        decor(-23); q=prism(name+'rk',rrect(23-16.7,-33.4,23+16.7,33.4,1.8),4,8,W,1.2,3,'room','outlet'); q.matrix_world=F@Matrix.Rotation(rad(3),4,'X'); sub('g2',rrect(23-17.3,-34,23+17.3,34,2),5.3,5.62,D,0)
        for x in (-23,23): screw(x,48.5); screw(x,-48.5)
def countertop():
    m=M('quartz').set(color=(.085,.078,.070),rough=.30,spec=.42,coat=.10,coatr=.14); n=m.noise(260,5,.7); c=m.mix(m.ramp(n.outputs['Fac'],0,1,.35,.7),(.068,.062,.056),(.112,.103,.093)); m.l(c,m.b.inputs['Base Color']); n2=m.noise(7,6,.65); n3=m.noise(34,4,.6); a=m.add('ShaderNodeMath',operation='MULTIPLY'); m.l(m.ramp(n2.outputs['Fac'],.24,.42,.38,.62),a.inputs[0]); m.l(m.ramp(n3.outputs['Fac'],.85,1.3,.3,.7),a.inputs[1]); m.l(a.outputs[0],m.b.inputs['Roughness'])
    prism('counter',[(0,4),(0,-444),(640,-444),(640,24)],-38,0,m.m,1.6,3,'room','counter')
    cream=plain('cream',(.70,.61,.47),.42,var=.05); box('cabinet',(316,-210,-106),(632,468,132),plain('cabin',(.45,.40,.33),.7),0,col='room',obj='cabinet'); box('drawer',(640,-212,-108),(18,452,122),cream,1.8,col='room',obj='cabinet')
    H=plain('blackmetal',(.018,.018,.018),.38); box('pull',(672,-272,-79),(9,137,9),H,1.2,col='room',obj='cabinet')
    for y in (-212,-332): box('pullp%d'%y,(659,y,-79),(22,9,9),H,1.,col='room',obj='cabinet')
IRON=lambda:plain('iron',(.016,.0155,.015),.50,spec=.36,var=.12,bump=.55,bs=1500)
def bar(name,a,b,w=10,h=15,z=18,mat=None,taper0=True,taper1=True,obj='grate'):
    """cast-iron finger: top at z, ends rounded and dropped"""
    a,b=np.array(a,float),np.array(b,float); L=np.linalg.norm(b-a); t=(b-a)/L; ds=[0,2,6,14]; S=[]; P=[]
    for i,d in enumerate(ds): P.append(a+t*d); S.append(((.55,.5),(.84,.8),(.97,.95),(1,1))[i] if taper0 else (1,1))
    for i,d in enumerate(ds[::-1]): P.append(b-t*d); S.append(((1,1),(.97,.95),(.84,.8),(.55,.5))[i] if taper1 else (1,1))
    path=[(p[0],p[1],z-h/2-h*(1-s[1])*.25) for p,s in zip(P,S)]; return sweep(name,path,rsec(w,h,3.2,4),mat or IRON(),'stove',obj,scale=S)
def grate(y0,y1,sgn,tag):
    """one grate section between y0 (rail with short fingers' roots, sgn=-1 towards -y) and y1"""
    I=IRON(); X=[118,178,237,296,355,413,474,535]
    rail=lambda n,y,s:sweep(n,[(100,y,0),(604,y,0)],[(-9*s,-20),(24*s,-20),(24*s,-13),(9*s,9),(-9*s,9)] if s>0 else [(9,-20),(9,9),(-9,9),(-24,-13),(-24,-20)],I,'stove','grate')
    rail('railA'+tag,y0-11,1); rail('railB'+tag,y1+9,-1) if False else sweep('railB'+tag,[(100,y1+8,-6),(604,y1+8,-6)],rsec(14,24,2.5,3),I,'stove','grate')
    for x in (103,602): bar('end%s%d'%(tag,x),(x,y0+2),(x,y1),14,32,18,I,False,False)
    for x in X:
        long=x in (237,474)
        if long: bar('f%s%d'%(tag,x),(x,y0+3),(x,y1),11,16,18,I,True,False)
        else: bar('fa%s%d'%(tag,x),(x,y0+3),(x,y0-93),10,15,18,I); bar('fb%s%d'%(tag,x),(x,y0-170),(x,y1),10,15,18,I,True,False)
        box('gus%s%d'%(tag,x),(x,y0-16,2),(9,26,20),I,2.5,2,'stove',(18,0,0),obj='grate')
    for x in (237,474): bar('cr%s%d'%(tag,x),(x-79,(y0+y1)/2-.5),(x+79,(y0+y1)/2-.5),11,15,18,I)
    for x in (103,602):
        for y in (y0-14,y1+14): box('foot%s%d%d'%(tag,x,y),(x,y,-22),(15,15,22),I,2,2,'stove',obj='grate')
def burner(x,y,r,lit,tag,cap=(.20,.20,.205)):
    E=plain('enamelring',(.012,.012,.012),.12,coat=.6); A=plain('alu',(.52,.50,.47),.38,1.); C=plain('capm'+tag,cap,.42,.0,spec=.4,var=.08)
    rev('drip'+tag,[(r+42,-29.5),(r+38,-26),(r+30,-25),(r+22,-28),(r+8,-29)],E,(x,y),0,'stove',128,obj='burner'); rev('base'+tag,[(r+4,-30),(r+4,-20),(r+1,-15),(r-3,-14),(0,-14)],A,(x,y),0,'stove',128,obj='burner')
    rev('cap'+tag,[(0,-15),(r+1.5,-15),(r+2.5,-13),(r+2,-8.5),(r-2,-6.2),(r-7,-5.6),(0,-5.4)],C,(x,y),0,'stove',128,obj='burner')
    if lit: flames(x,y,r,tag)
def flamemat():
    m=M('flame'); n=m.n; out=n['Material Output']; m.t.nodes.remove(m.b); uv=m.add('ShaderNodeUVMap',uv_map='UVMap'); sx=m.add('ShaderNodeSeparateXYZ'); m.l(uv.outputs[0],sx.inputs[0]); lw=m.add('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=.45
    rp=m.add('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=0; e[0].color=(.02,.12,1,1); e[1].position=1; e[1].color=(.10,.06,.9,1); k=rp.color_ramp.elements.new(.35); k.color=(.03,.22,1,1); k=rp.color_ramp.elements.new(.7); k.color=(.12,.30,1,1); m.l(sx.outputs[1],rp.inputs[0])
    em=m.add('ShaderNodeEmission'); m.l(rp.outputs[0],em.inputs[0]); st=m.add('ShaderNodeMath',operation='MULTIPLY'); m.l(m.ramp(sx.outputs[1],11,1.2),st.inputs[0]); m.l(m.ramp(lw.outputs['Facing'],.35,1.5),st.inputs[1]); m.l(st.outputs[0],em.inputs[1]); tr=m.add('ShaderNodeBsdfTransparent'); ad=m.add('ShaderNodeAddShader'); m.l(em.outputs[0],ad.inputs[0]); m.l(tr.outputs[0],ad.inputs[1]); m.l(ad.outputs[0],out.inputs['Surface']); return m.m
def flames(x,y,r,tag):
    if os.environ.get('FLAME','0')=='0': return
    rng=np.random.default_rng(7); fm=flamemat(); N=40; V,Fc,UV=[],[],[]
    for i in range(N):
        a=2*math.pi*(i+.5)/N; L=rng.uniform(17,23); w=3.4; k=10; s=8; base=len(V); up=rng.uniform(.62,.85); tw=rng.normal(0,.10)
        for j in range(k+1):
            t=j/k; rr=r+3+L*t*(1-.35*t); zz=-10.5+L*up*t**1.7; wd=w*(math.sin(math.pi*min(1,t*.8+.18))**.7)*(1-t**3)+.05; aa=a+tw*t*t*.5
            for q in range(s): b=2*math.pi*q/s; V.append(((x+rr*math.cos(aa)-wd*math.cos(b)*math.sin(aa))*MM,(y+rr*math.sin(aa)+wd*math.cos(b)*math.cos(aa))*MM,(zz+wd*.8*math.sin(b))*MM))
        for j in range(k):
            for q in range(s): p=(q+1)%s; Fc.append((base+j*s+q,base+j*s+p,base+(j+1)*s+p,base+(j+1)*s+q)); UV+=[(q/s,j/k),(p/s,j/k),(p/s,(j+1)/k),(q/s,(j+1)/k)]
    me=mesh('flames',V,Fc); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',[c for p in UV for c in p]); o=add(me,'flames'+tag,fm,'stove',80,'flame'); o.visible_shadow=False
def stove():
    E=M('enamel').set(color=(.010,.010,.010),rough=.13,coat=.5,coatr=.05); n=E.noise(9,6,.7); E.l(E.ramp(n.outputs['Fac'],.09,.34,.42,.72),E.b.inputs['Roughness']); E=E.m
    Y0,Y1=-447.5,-1207.5; ym=(Y0+Y1)/2; prism('stovepan',rrect(6,Y1,612,Y0,6),-60,-29.5,E,1.5,2,'stove','stove')
    for y,s in ((Y0-3.5,1),(Y1+3.5,-1)): box('lip%d'%s,(309,y,-14),(606,7,32),E,2,2,'stove',obj='stove')
    box('lipf',(611,ym,-14),(8,760,26),E,2,2,'stove',obj='stove'); V=plain('ventblk',(.020,.020,.020),.4,spec=.45,var=.08); box('vent',(47,ym,0),(82,758,24),V,2.5,3,'stove',obj='stove')
    for i in range(11): box('vs%d'%i,(66,Y0-52-i*66,11.6),(26,50,1.6),plain('hole',(.002,.002,.002),.9),.2,1,'stove',obj='stove')
    grate(-458,-718,-1,'R'); grate(-958,-1198,-1,'L')
    burner(481,-592,58,True,'FR'); burner(252,-590,44,False,'BR',(.05,.05,.05)); burner(481,-1078,46,False,'FL',(.05,.05,.05)); burner(252,-1078,40,False,'BL',(.05,.05,.05))
    # griddle
    g=M('griddle').set(rough=.5,spec=.32); n=g.noise(5,8,.72); g.l(g.ramp(n.outputs['Fac'],.40,.62,.35,.7),g.b.inputs['Roughness']); gt=g.tex('t_griddle.png'); g.l(gt.outputs['Color'],g.b.inputs['Base Color']); sc=g.noise(700,3,.7); g.bump(sc.outputs['Fac'],.12,.0003); G2=g; g=plain('griddleside',(.020,.018,.016),.5,spec=.32,var=.08)
    o=prism('griddle',rrect(90,-956,612,-720,7),6,17,G2.m,2.5,3,'stove','griddle'); uvl=o.data.uv_layers.new(name='UVMap')
    for lp in o.data.loops: v=o.data.vertices[lp.vertex_index].co; uvl.data[lp.index].uv=((v.x/MM-60)/580,(v.y/MM+1000)/310)
    rim=[(q[0],q[1],19) for q in rrect(95,-951,607,-725,8,6)]; sweep('griddlerim',rim,rsec(9,8,2.5,3),g,'stove','griddle',closed=True)
    for x,w in ((575,40),(122,40)): box('gstep%d'%x,(x+(10 if x>300 else -10),-838,18),(w-14,214,5),g,2,2,'stove',obj='griddle')
    # sloped control panel: local x = along +y, local y = up the slope, local z = outward
    t=rad(-16.7); up=Vector((-math.cos(t),0,-math.sin(t))); al=Vector((0,1,0)); nn=al.cross(up); F=Matrix.Translation(Vector((616,0,-1.5))*MM)@Matrix((al,up,nn)).transposed().to_4x4()
    S=M('panelsteel').set(color=(.40,.365,.315),metal=1.,rough=.30,aniso=.6,anisor=.0); a=S.noise(420,2,.6,stretch=(.012,1,1)); S.bump(a.outputs['Fac'],.05,.0002); u=S.tex('t_print.png','Non-Color'); k=S.noise(6,4,.6); S.l(S.ramp(k.outputs['Fac'],.24,.40,.35,.7),S.b.inputs['Roughness']); S.l(S.mix(u.outputs['Color'],(.40,.365,.315),(.012,.012,.012)),S.b.inputs['Base Color']); iv=S.add('ShaderNodeMath',operation='SUBTRACT'); iv.inputs[0].default_value=1; S.l(u.outputs['Color'],iv.inputs[1]); S.l(iv.outputs[0],S.b.inputs['Metallic'])
    o=prism('panel',rrect(Y1,-141,Y0,0,2.5,4),-26,0,S.m,1.4,3,'stove','stove'); me=o.data; uvl=me.uv_layers.new(name='UVMap')
    for lp in me.loops: v=me.vertices[lp.vertex_index].co; uvl.data[lp.index].uv=((v.x/MM-Y1)/760,1+(v.y/MM)/140)
    o.matrix_world=F
    G=M('panelglass').set(rough=.30,coat=.6,coatr=.10); tx=G.tex('t_glass.png'); te=G.tex('t_glass_e.png'); G.l(tx.outputs['Color'],G.b.inputs['Base Color']); G.l(te.outputs['Color'],G.b.inputs['Emission Color']); G.b.inputs['Emission Strength'].default_value=3.2
    o=prism('oglass',rrect(-973,-111,-709,-28,3.5,5),0,1.0,G.m,0,1,'stove','stove'); uvl=o.data.uv_layers.new(name='UVMap')
    for lp in o.data.loops: v=o.data.vertices[lp.vertex_index].co; uvl.data[lp.index].uv=((v.x/MM+973)/264,(v.y/MM+111)/83)
    o.matrix_world=F; rimm=steel('rimsteel',(.72,.69,.64),.2); o=sweep('ogrim',[(q[0],q[1],.8) for q in rrect(-974,-112,-708,-27,4,6)],rsec(1.8,1.8,.5,2),rimm,'stove','stove',closed=True); o.matrix_world=F
    for y,rot in ((-489,0),(-562,91),(-636,0),(-1097,0),(-1170,0)): knob(F@Matrix.Translation((y*MM,-70*MM,0)),rot,'k%d'%y)
    # front below the panel
    x1=616+141*math.cos(t); zf=-1.5+141*math.sin(t); box('front',(x1-8,ym,zf-66),(20,758,118),steel('fronts',(.42,.39,.35),.28,(1,.02,1)),3,3,'stove',obj='stove'); box('vents',(x1+2.2,ym,zf-30),(2,420,5),plain('hole',(.002,.002,.002),.9),.3,1,'stove',obj='stove')
def knob(F,rot,n):
    b=steel('knobside',(.66,.62,.55),.20,(1,1,.02)); tm=M('knobtop').set(color=(.68,.64,.56),metal=1.,rough=.22,aniso=.85); tg=tm.add('ShaderNodeTangent',direction_type='RADIAL',axis='Z'); tm.l(tg.outputs[0],tm.b.inputs['Tangent']); k=tm.m
    o=rev(n+'skirt',[(0,0),(29.5,0),(29.5,2.6),(28,4),(27.2,4.6)],b,col='stove',obj='knob'); o.matrix_world=F; o=rev(n+'body',[(27,4),(26.6,16),(25.4,19),(24,19.6),(0,19.6)],b,col='stove',obj='knob'); o.matrix_world=F; o=rev(n+'face',[(24.6,19.5),(23.6,20.1),(0,20.1)],k,col='stove',obj='knob',round_=False); o.matrix_world=F
    sec=[(-9.6,-25.8),(9.6,-25.8),(9.6,25.8),(-9.6,25.8)]; G=F@Matrix.Rotation(rad(rot),4,'Z'); o=prism(n+'grip',rrect(-10.4,-26.4,10.4,26.4,3.4,6),19,35,b,3.2,4,'stove','knob'); o.matrix_world=G; o=box(n+'mark',(0,16.5,35),(4.2,12,1.1),plain('markb',(.01,.01,.01),.4),.3,1,'stove',obj='knob'); bpy.context.view_layer.update(); o.matrix_world=G@o.matrix_world
