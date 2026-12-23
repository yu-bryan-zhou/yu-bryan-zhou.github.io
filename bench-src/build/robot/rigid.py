"""v3. One Franka motion planned for the estimated scene (handle grasp), run in the true scene. MuJoCo. Table top z=0, x right, y away from the camera, metres.
rigid.py CLIP VER "dict(...)" OUTNAME   |   rigid.py sweep CLIP VER "[dict(...),...]" (parallel, prints one line each)"""
import mujoco,numpy as np,json,math,sys
import xml.etree.ElementTree as ET
R='/data2/bryanzhou008/robodojo/hf/Assets/Robots/franka/'
MR,MH,HX,HW,HT,Z0,Z1=.041,.095,.031,.0145,.0085,.021,.079      # mug radius, height, handle reach, strap width and thickness, handle span
CX,CY,CTOP=.26,0.,.006; FPS=30; NF=156; GS=.86      # wine glass scale: 194 mm tall
BASE=dict(det=0.,yaw=0.,hw=.0145,mu=.13,mt=.02,ck=1.3,sc=1.,mass=.59,gx=.140,gy=.130,F=34.,L=.132,pit=40,gap=.0032,dz=.010,wide=.030,t_pre0=.20,t_pre1=.62,t_app=.88,t_c0=.90,t_c1=1.06,t_l0=1.10,La=.045,da=.50,t_lb=1.42,db=.50,c0=1.0,c1=2.35,l0=2.55,ld=.70,hold=60,stop=0,dl=0.,ad=.16,a0=.06,rel=.80,ret0=1.0,ret1=1.75)
VERS=dict(A={},B=dict(det=.115,yaw=-42.,gx=.125,gy=-.055,c0=1.0,c1=2.60,l0=2.80,dl=.70))
CLIP=dict(ok=lambda v:{},dist=lambda v:dict(gy=VERS[v].get('gy',BASE['gy'])+(-.08 if v=='A' else .08)),mass=lambda v:dict(mass=.812 if v=="A" else .74,stop=1),size=lambda v:dict(sc=1.2,hw=.024,stop=1))
u=ET.parse(R+'panda.urdf').getroot(); J={j.find('child').get('link'):j for j in u.findall('joint')}
def org(j): o=j.find('origin'); return [float(v) for v in o.get('xyz','0 0 0').split()],[float(v) for v in o.get('rpy','0 0 0').split()]
def quat(rpy):
    a,b,c=[v/2 for v in rpy]; cr,sr,cp,sp,cy,sy=math.cos(a),math.sin(a),math.cos(b),math.sin(b),math.cos(c),math.sin(c)
    return [cr*cp*cy+sr*sp*sy,sr*cp*cy-cr*sp*sy,cr*sp*cy+sr*cp*sy,cr*cp*sy-sr*sp*cy]
fm=lambda v:' '.join('%.6f'%x for x in v)
def run(name,VER,over=None,verbose=True):
    P=dict(BASE); P.update(VERS[VER]); P.update(CLIP[name](VER)); P.update(over or {}); P['l0']=9. if P['stop'] else P['l0']; K=P['sc']; F=P['F']; T=NF/FPS
    GX=-(MR+HX-HT/2); GZ=.053; BX=float(P.get('bx',-.62)); BY=float(P.get('by',.05)); body=close=''
    for i in range(8):
        if i==0: body+=f'<body name="link0" pos="{BX} {BY} {P.get("bz",-.3)}">'
        else:
            j=J['panda_link%d'%i]; p,q=org(j); l=j.find('limit'); body+=f'<body name="link{i}" pos="{fm(p)}" quat="{fm(quat(q))}" gravcomp="1"><inertial pos="0 0 0" mass="2" diaginertia=".02 .02 .02"/><joint name="j{i}" axis="0 0 1" range="{l.get("lower")} {l.get("upper")}" damping="5" armature=".1"/>'
        close+='</body>'
    hand='''<body name="hand" pos="0 0 .107" euler="0 0 -0.785398" gravcomp="1"><inertial pos="0 0 .03" mass=".7" diaginertia=".003 .003 .003"/>
<geom type="box" size=".028 .095 .030" pos="0 0 .033" friction=".3"/><site name="tcp" pos="0 0 .1034"/>'''+''.join(f'''<body name="finger{s}" pos="0 0 .0584" gravcomp="1"><inertial pos="0 0 .03" mass=".05" diaginertia="1e-4 1e-4 1e-4"/><joint name="f{s}" type="slide" axis="0 {y} 0" range="0 .04" damping="6" armature=".05"/>
<geom type="box" size=".010 .0055 .010" pos="0 {y*.0055} .0445" friction="{P["mu"]} {P["mt"]} .0005" condim="6"/><geom type="box" size=".010 .0075 .018" pos="0 {y*.0125} .020" friction=".3"/></body>''' for s,y in((1,1),(2,-1)))+'</body>'
    def ring(r,h,t,mass,n=24): return ''.join(f'<geom type="box" size="{t/2} {r*math.tan(math.pi/n):.5f} {h/2}" pos="{(r-t/2)*math.cos(a):.5f} {(r-t/2)*math.sin(a):.5f} {h/2}" euler="0 0 {a:.5f}" mass="{mass/n}" friction=".12 .004 .0005" condim="6"/>' for a in np.arange(n)*2*math.pi/n)
    def strap(n=9):      # handle on the robot side (-x): a flat strap bent in the xz plane
        c=np.array([(-(MR-.004+(HX+.004-HT/2)*abs(math.cos(a))**.62),(Z0+Z1)/2+(Z1-Z0-HT)/2*math.sin(a)) for a in np.linspace(math.pi/2,-math.pi/2,n+1)])*K
        return ''.join(f'<geom type="box" size="{np.linalg.norm(b-a)/2+.001*K:.5f} {P["hw"]*K/2:.5f} {HT*K/2:.5f}" pos="{(a+b)[0]/2:.5f} 0 {(a+b)[1]/2:.5f}" euler="0 {-math.atan2(*(b-a)[::-1]):.5f} 0" mass=".004" friction="{P["mu"]} {P["mt"]} .0005" condim="6"/>' for a,b in zip(c[:-1],c[1:]))
    M=P['mass']; mug=ring(MR*K,MH*K,.0048,M*.42)+f'<geom type="cylinder" size="{MR*K-.003} .003" pos="0 0 .003" mass="{M*.16}" friction=".45 .008 .001"/><geom type="cylinder" size="{MR*K-.007} {.025*K}" pos="0 0 {.035*K}" mass="{M*.36}" contype="0" conaffinity="0"/>'+strap()
    prof=[(a*GS,z*GS) for a,z in((.016,.100),(.031,.114),(.0405,.136),(.043,.158),(.0395,.190),(.034,.225))]      # wine glass bowl
    vb=' '.join(f'{a*math.cos(t):.5f} {a*math.sin(t):.5f} {z:.5f}' for a,z in prof for t in np.arange(24)*math.pi/12)
    glass=f'<geom type="mesh" mesh="bowl" mass=".060" friction=".25 .01 .001"/><geom type="cylinder" size=".0035 {.05*GS:.4f}" pos="0 0 {.052*GS:.4f}" mass=".012"/><geom type="cylinder" size="{.035*GS:.4f} .0018" pos="0 0 .0018" mass=".045" friction=".3"/>'
    xml=f'''<mujoco><compiler angle="radian"/><option timestep=".001" integrator="implicitfast" cone="elliptic" impratio="10"/><asset><mesh name="bowl" vertex="{vb}"/></asset><worldbody>
<geom name="table" type="box" size="1.2 .9 .05" pos="0 0 -.05" friction=".45 .008 .001"/><geom name="coaster" type="cylinder" size=".050 {CTOP/2}" pos="{CX} {CY} {CTOP/2}" friction="{P['ck']}"/><geom name="cork" type="cylinder" size=".056 .0025" pos="0 0 .0025" friction="{P['ck']} .01 .001"/>
{body}{hand}{close}<body name="mug" pos="0 0 .005"><freejoint/>{mug}</body><body name="glass" pos="{P['gx']} {P['gy']} 0"><freejoint/>{glass}</body></worldbody>
<equality><joint joint1="f1" joint2="f2" solref=".005 1"/></equality>
<actuator>{''.join(f'<position joint="j{i}" kp="{k}" kv="{2.4*math.sqrt(k):.0f}" forcerange="-{f} {f}"/>' for i,k,f in((1,3500,87),(2,3500,87),(3,3500,87),(4,3500,87),(5,2000,40),(6,2000,40),(7,2000,40)))}<motor joint="f1"/><motor joint="f2"/></actuator></mujoco>'''
    m=mujoco.MjModel.from_xml_string(xml); d=mujoco.MjData(m); ik=mujoco.MjData(m); site=m.site('tcp').id; pit=math.radians(P['pit'])
    def orient(psi): c,n=math.cos(psi),math.sin(psi); ap=np.array([math.cos(pit)*c,math.cos(pit)*n,-math.sin(pit)]); yy=np.array([n,-c,0]); return np.column_stack([np.cross(yy,ap),yy,ap])
    mid=np.array([0,-.3,0,-2.3,0,2.4,.8]); lo,hi=m.jnt_range[:7].T
    def solve(target,q,n,g=.5):
        pos,Rt=target
        for _ in range(n):
            ik.qpos[:7]=q; mujoco.mj_kinematics(m,ik); mujoco.mj_comPos(m,ik); Rc=ik.site_xmat[site].reshape(3,3); e=np.r_[pos-ik.site_xpos[site],.5*sum(np.cross(Rc[:,k],Rt[:,k]) for k in range(3))]
            jp=np.zeros((3,m.nv)); jr=jp.copy(); mujoco.mj_jacSite(m,ik,jp,jr,site); A=np.vstack([jp,jr])[:,:7]; I=np.linalg.pinv(A,rcond=.02); q=np.clip(q+g*I@e+(.05*(np.eye(7)-I@A)@(mid-q) if n>9 else 0),lo+.02,hi-.02)
        return q,np.linalg.norm(e)
    G=np.array([GX+.002,0,GZ+.005+P['dz']]); L=P['L']; plan=HW/2+P['gap']      # finger opening planned from the estimated strap width
    s_=lambda t,a,b:(lambda x:x*x*x*(10-15*x+6*x*x))(np.clip((t-a)/(b-a),0,1))
    def key(t):      # approach along the finger direction, close, lift, carry, lower, release, retreat
        c0,c1=P['c0'],P['c1']; md=(c0+c1)/2; psi=math.radians(P['yaw'])*s_(t,c0+P['dl']-.1,md+.15); c,n=math.cos(psi),math.sin(psi); w=np.array([CX,CY,0])*s_(t,c0,c1)+np.array([0,P['det'],0])*(s_(t,c0+P['dl']-.25,md)-s_(t,md,c1+.1))
        p=w+np.array([c*G[0],n*G[0],G[2]])+np.array([0,0,.055])*(1-s_(t,.0,P['t_app']-.12))-np.array([P['ad'],0,0])*(1-s_(t,P['a0'],P['t_app']))+np.array([0,0,1])*(P['La']*s_(t,P['t_l0'],P['t_l0']+P['da'])+(L-P['La'])*s_(t,P['t_lb'],P['t_lb']+P['db']))-np.array([0,0,L-CTOP+.0045])*s_(t,P['l0'],P['l0']+P['ld'])
        return p-np.array([.12*c,.12*n,-.03])*s_(t,P['l0']+P['ret0'],P['l0']+P['ret1']),orient(psi)
    ROCK=P.get('rock',9.)
    q,e=solve(key(0),mid.copy(),600); d.qpos[:7]=q; d.qpos[7:9]=P['wide']; ik0=e
    B=['link%d'%i for i in range(8)]+['hand','finger1','finger2','mug','glass']; fr=[]; ev=[]; mb,gb=m.body('mug').id,m.body('glass').id; mind=(0,0)
    for s in range(int(round(T*1000))+6):
        t=s*.001
        if s%4==0: q,e=solve(key(t),q,3,1.); mind=max((e,t),mind)
        d.ctrl[:7]=q; w=d.qpos[7]; dw=d.qvel[7]; rel=t>P['l0']+P['rel']; op=P['wide']+(plan-P['wide'])*s_(t,P['t_pre0'],P['t_pre1']) if not rel else plan+.012*s_(t,P['l0']+P['rel'],P['l0']+P['rel']+.25)
        ramp=min(1,max(0,(t-P['t_c0'])/(P['t_c1']-P['t_c0']))); d.ctrl[7:9]=np.clip(-900*(w-op)-25*dw,-P['hold'],P['hold']) if t<P['t_c0'] or rel else -F*ramp; mujoco.mj_step(m,d)
        u_=d.xmat[gb].reshape(3,3); ww=u_@d.qvel[18:21]      # a rocking glass loses energy each time its foot slaps back: damping only while it returns upright
        if .90<u_[2,2]<.99999 and np.cross(ww,u_[:,2])[2]>0: d.qvel[18:21]*=1-.001*ROCK
        for k in range(d.ncon):
            c=d.contact[k]; b=(m.geom_bodyid[c.geom1],m.geom_bodyid[c.geom2])
            for o,n in((mb,'mug'),(gb,'glass')):
                if o in b:
                    wr=np.zeros(6); mujoco.mj_contactForce(m,d,k,wr); other=m.body(b[0]+b[1]-o).name
                    if t>.1 and wr[0]>(3 if n=='glass' else 15 if other=='world' else 6): ev.append((round(t,3),n,other,round(float(wr[0])),np.round(c.pos,3).tolist()))
        if s%5==0: fr.append(dict(t=t,**{b:[*map(float,d.body(b).xpos),*map(float,d.body(b).xquat)] for b in B},**{'v_'+n:[float(v) for v in d.qvel[a:a+6]] for n,a in(('mug',9),('glass',15))}))
    P.update(MR=MR*K,MH=MH*K,strap=P['hw']*K,strap_est=HW); up=lambda n:d.body(n).xmat.reshape(3,3)[2,2]
    tl=[math.degrees(math.acos(max(-1,min(1,1-2*(f['mug'][4]**2+f['mug'][5]**2))))) for f in fr]; out=dict(P=P,fr=fr,ev=ev,cx=CX,ctop=CTOP,NF=NF,FPS=FPS)
    lines=[f'{name}_{VER} ik0 {ik0:.4f} worst {mind[0]:.3f}@{mind[1]:.2f} mug end {np.round(d.body("mug").xpos,3)} up {up("mug"):.2f} glass end {np.round(d.body("glass").xpos,3)} up {up("glass"):.2f} maxtilt {max(tl):.0f}']; last={}
    for e_ in ev:
        k=e_[1:3]
        if e_[0]-last.get(k,-9)>.06: lines.append('  ev '+str(e_))
        last[k]=e_[0]
    lines.append('  '+' '.join('%.2f:(%.3f %.3f %.3f)%.0f'%(f['t'],*f['mug'][:3],tl[i]) for i,f in list(enumerate(fr))[::40]))
    if verbose: print('\n'.join(lines),flush=True)
    return out,tl
def land(o,tl):     # first floor contact after the mug has been lifted
    fr=o['fr']; z=np.array([f['mug'][2] for f in fr]); hi=np.argmax(z); 
    for i in range(hi,len(fr)):
        c=[e for e in o['ev'] if e[1]=='mug' and e[2]=='world' and abs(e[0]-fr[i]['t'])<.004]
        if c: f=fr[i-1]; v=np.array(f['v_mug']); return dict(t=round(fr[i]['t'],3),peak=round(float(z.max()),3),at=np.round(f['mug'][:3],3).tolist(),tilt=round(tl[i-1]),v=np.round(v[:3],2).tolist(),w=round(float(np.linalg.norm(v[3:])),1),hit=c[0][4])
    return dict(peak=round(float(z.max()),3))
def _one(a):
    try: o,tl=run(a[0],a[1],a[2],False); return a[2],land(o,tl),[round(x,3) for x in o['fr'][-1]['mug'][:3]],round(max(tl)),[round(x,3) for x in o['fr'][-1]['glass'][:3]],[e for e in o['ev'] if e[1]=='glass'][:1]
    except Exception as ex: return a[2],'ERR '+repr(ex)
if __name__=='__main__':
    if sys.argv[1]=='sweep':
        from multiprocessing import Pool
        L=eval(sys.argv[4]); 
        with Pool(min(len(L),40)) as p:
            for r in p.imap(_one,[(sys.argv[2],sys.argv[3],x) for x in L]): print(r,flush=True)
    else:
        o,tl=run(sys.argv[1],sys.argv[2],eval(sys.argv[3]) if len(sys.argv)>3 else {}); print('  land',land(o,tl)); json.dump(o,open(f'out/{sys.argv[4] if len(sys.argv)>4 else sys.argv[1]+"_"+sys.argv[2]}.json','w'))
