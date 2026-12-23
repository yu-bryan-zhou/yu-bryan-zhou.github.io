"""Pieces take over from the intact object at impact; big pieces are clusters that split again when a later hit is hard enough. args: clip object mesh t0 ix iy iz seed"""
import mujoco,numpy as np,json,sys,math
clip,o,mesh,t0,ix,iy,iz,seed=sys.argv[1:9]; PUSH=float(sys.argv[9]) if len(sys.argv)>9 else .24      # outward push of the coffee on the wall pieces, m/s
t0=float(t0); ipb=np.array([float(ix),float(iy),float(iz)]); rng=np.random.default_rng(int(seed)); D=json.load(open(f'out/{clip}.json')); Z=np.load(f'mesh/{mesh}.npz'); fr=D['fr']; G=o=='glass'
def Rm(q): r=np.zeros(9); mujoco.mju_quat2Mat(r,np.asarray(q,float)); return r.reshape(3,3)
k0=int(t0/.005); f0=fr[k0]; p0=np.array(f0[o][:3]); q0=np.array(f0[o][3:]); R0=Rm(q0); a=fr[k0-3]; v0=(p0-np.array(a[o][:3]))/.015; w0=R0@np.array(f0['v_'+o][3:]); ip=p0+R0@ipb
vi=np.r_[0,np.cumsum(Z['nv'])]; n=len(Z['nv']); VV=[Z['V'][vi[i]:vi[i+1]] for i in range(n)]; C=np.array([(v.min(0)+v.max(0))/2 for v in VV])
from scipy.spatial import ConvexHull
def vol(i):
    F=Z['F'][np.r_[0,np.cumsum(Z['nf'])][i]:np.r_[0,np.cumsum(Z['nf'])][i+1]]; t=VV[i][F]; return abs(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
rho=2500. if G else 2300.; ms=np.array([max(vol(i)*rho,1.2e-4) for i in range(n)]); print('mass g',round(ms.sum()*1e3,1),'pieces',n)
HU=[]        # each piece: one or more convex parts, so a cup-shaped piece stays hollow
def hull(U):
    U=U+rng.normal(0,1e-5,U.shape); h=U[ConvexHull(U).vertices]; h=h[rng.permutation(len(h))[:60]] if len(h)>60 else h; m_=h.mean(0); return m_+(h-m_)*.95
KS=D['P'].get('sc',1.)
for i in range(n):
    V_=VV[i]; parts=[V_]
    if not G:
        r_=np.hypot(V_[:,0],V_[:,1]); a_=np.arctan2(V_[:,1],V_[:,0]); lab=np.floor((a_-a_.min()*0+math.pi)/(math.pi/5)).astype(int); wide=np.ptp(np.unwrap(np.sort(a_))) if len(a_) else 0
        strap=r_>(.041+.0015)*KS; fl=(V_[:,2]<.0125*KS)&(r_<.037*KS); lab=np.where(strap,20+np.floor((V_[:,2]/KS-.018)/.0128).astype(int),lab); lab=np.where(fl,40,lab)
        if i<2 or strap.sum()>200 or len(np.unique(lab))>3: parts=[V_[lab==k] for k in np.unique(lab) if (lab==k).sum()>40]
    H_=[]
    for q in parts:
        try: H_.append(hull(q-C[i]))
        except Exception: pass
    HU.append(H_ or [hull(V_-C[i])])
dimp=np.linalg.norm(C-ipb,axis=1); grp=np.arange(n)       # clusters: only far from the impact
def merge(seedk,members):
    cen=C[members]; S=[cen[np.argmin(np.linalg.norm(cen-ipb,axis=1))]]
    while len(S)<seedk: S.append(cen[np.argmax(np.min(np.linalg.norm(cen[:,None]-np.array(S)[None],axis=2),axis=1))])
    return np.argmin(np.linalg.norm(cen[:,None]-np.array(S)[None],axis=2),axis=1)
far=np.nonzero((dimp>(.045 if G else .055))&((np.arange(n)>1) if not G else True))[0]
if len(far)>5: L=merge(max(3,len(far)//(4 if G else 2)),far); grp[far]=1000+L
GLS=''      # the standing wine glass is an obstacle for the pieces of the mug
if not G:
    g_=fr[-1]['glass'][:3]
    for r_,z0,z1 in((.0290,0.,.0022),(.0180,.0022,.0040),(.0060,.0040,.0120),(.0032,.0120,.0830),(.0260,.0830,.1000),(.0360,.1000,.1500)): GLS+=f'<geom type="cylinder" size="{r_} {(z1-z0)/2}" pos="{g_[0]} {g_[1]} {(z0+z1)/2}" contype="2" conaffinity="1" friction=".3"/>'
def build(groups,states,coll):
    A='';B=''; gi=sorted(set(groups)); 
    for i in range(n):
        for j_,h_ in enumerate(HU[i]): A+=f'<mesh name="s{i}_{j_}" vertex="{" ".join("%.6f"%x for x in h_.ravel())}" inertia="convex"/>'
    for g in gi:
        mem=np.nonzero(groups==g)[0]; c=states[g][0]; B+=f'<body name="g{g}" pos="{c[0]} {c[1]} {c[2]}" quat="{" ".join(map(str,states[g][1]))}"><freejoint/>'
        for i in mem:
            r=C[i]-states[g][4]
            for j_ in range(len(HU[i])): B+=f'<geom type="mesh" mesh="s{i}_{j_}" pos="{r[0]} {r[1]} {r[2]}" mass="{ms[i]/len(HU[i])}" friction="{.24 if G else .5} .005 .0016" condim="6" contype="{5 if coll else 1}" conaffinity="{6 if coll else 2}" solref="{".005 .55" if G else ".008 1"}"/>'
        B+='</body>'
    xm=f'''<mujoco><size memory="300M"/><option timestep=".0005" integrator="implicitfast"/><asset>{A}</asset><worldbody><geom type="plane" size="2 2 .1" contype="2" conaffinity="1" friction=".3" solref=".005 .6"/><geom type="cylinder" size=".050 .003" pos="{D['cx']} 0 .003" contype="2" conaffinity="1"/><geom type="cylinder" size=".056 .0025" pos="0 0 .0025" contype="2" conaffinity="1"/>
{GLS}<body name="mugm" mocap="true" pos="0 0 -1"><geom type="cylinder" size="{D['P']['MR']} {D['P']['MH']/2}" pos="0 0 {D['P']['MH']/2}" contype="2" conaffinity="1" solref=".02 1"/></body><body name="handm" mocap="true" pos="0 0 -1"><geom type="box" size=".03 .1 .03" pos="0 0 .033" contype="2" conaffinity="1" solref=".02 1"/></body>{B}</worldbody></mujoco>'''
    m=mujoco.MjModel.from_xml_string(xm); d=mujoco.MjData(m); d.qpos[:]=np.concatenate([np.r_[states[g][0],states[g][1]] for g in gi])
    for k,g in enumerate(gi): d.qvel[6*k:6*k+3]=states[g][2]; d.qvel[6*k+3:6*k+6]=states[g][3]
    return m,d,gi
st={}
def lift():      # no piece may start below the table
    for g in set(grp):
        X,q,v,w,c0=st[g]; R=Rm(q); lo=min((X+(np.vstack(HU[i])+C[i]-c0)@R.T)[:,2].min() for i in np.nonzero(grp==g)[0])
        if lo<2e-4: st[g]=(X+np.array([0,0,2e-4-lo]),q,np.array([v[0],v[1],max(v[2],-.2)]),w,c0)
for g in sorted(set(grp)):
    mem=np.nonzero(grp==g)[0]; c=(C[mem]*ms[mem,None]).sum(0)/ms[mem].sum(); r=R0@c; x=p0+r; u=x-ip; dist=np.linalg.norm(u); u=u/max(dist,.012); u[2]=abs(u[2])*.35
    e=(.42 if G else .16)*math.exp(-dist/.045)*rng.uniform(.3,1.7)/len(mem)**.5; v=v0*(1. if G else .8)+np.cross(w0,r)*(1. if G else .6); c2=np.array([c[0],c[1],0.]); rad=R0@(c2/max(np.linalg.norm(c2),.02)); v=v+(0 if G or 0 in mem else 1)*PUSH*rad*rng.uniform(.6,1.3); st[g]=(x,q0.copy(),v+u*e+rng.normal(0,.03,3),R0.T@w0+rng.normal(0,2.5 if G else 1.0,3),c)
def damp(d,s):      # rocking and rolling die out, piece by piece
    if s*.005<.7: return
    q_=d.qvel.reshape(-1,6); q_*=np.where((np.linalg.norm(q_[:,:3],axis=1)<.45)&(d.qpos.reshape(-1,7)[:,2]<.04),.9925 if G else .994,1.)[:,None]
T=D['fr'][-1]['t']; steps=int(round((T-t0)/.005)); out=np.zeros((steps+1,n,7),np.float32); lift(); m,d,gi=build(grp,st,not G); coll=not G; ns=0; nxt=5000; last={}
for s in range(steps+1):
    for k,g in enumerate(gi):
        q=d.qpos[7*k:7*k+7]; R=Rm(q[3:]); mem=np.nonzero(grp==g)[0]; out[s,mem,:3]=q[:3]+(C[mem]-st[g][4])@R.T; out[s,mem,3:]=q[3:]
    f=fr[min(k0+s,len(fr)-1)]
    for nm,b in(('mugm','mug'),('handm','hand')):
        if b!=o: j=m.body(nm).mocapid[0]; d.mocap_pos[j]=f[b][:3]; d.mocap_quat[j]=f[b][3:]
    hit=set(); 
    for _ in range(10):
        vb=d.qvel.copy(); d.qvel[:]=np.clip(d.qvel,-45,45); mujoco.mj_step(m,d); damp(d,s)
        dv=np.linalg.norm((d.qvel-vb).reshape(-1,6)[:,:3],axis=1)
        hit|={gi[k] for k in np.nonzero(dv>(.16 if G else .30))[0]}
    hit={g for g in hit if (grp==g).sum()>1 and s-last.get(g,-9)>3 and s>1}
    if hit or (not coll and s*.005>.14):
        for k,g in enumerate(gi): q=d.qpos[7*k:7*k+7].copy(); st[g]=(q[:3],q[3:],d.qvel[6*k:6*k+3].copy(),d.qvel[6*k+3:6*k+6].copy(),st[g][4])
        for g in hit:
            mem=np.nonzero(grp==g)[0]; L=merge(2 if len(mem)<4 else 3,mem); X,q,v,w,c0=st[g]; R=Rm(q)
            for l in sorted(set(L)): mm=mem[L==l]; nxt+=1; c=(C[mm]*ms[mm,None]).sum(0)/ms[mm].sum(); r=R@(c-c0); st[nxt]=(X+r,q,v+np.cross(R@w,r)+rng.normal(0,.05,3),w+rng.normal(0,2,3),c); grp[mm]=nxt; last[nxt]=s
            ns+=1
        coll=coll or s*.005>.14; lift(); m,d,gi=build(grp,st,coll)
e=out[-1]; P_=out[-1]; print('  '+' '.join('(%.2f %.2f %.3f)'%tuple(P_[i,:3]) for i in range(n)) if not G else ''); print(clip,'splits',ns,'final bodies',len(gi),'spread x %.2f %.2f y %.2f %.2f z max %.3f min %.3f'%(e[:,0].min(),e[:,0].max(),e[:,1].min(),e[:,1].max(),e[:,2].max(),e[:,2].min()),'last speed %.2f'%np.abs(d.qvel).max())
# dust and slivers: points with bounce and friction
nd=520 if G else 200; sd=(rng.pareto(2.2,nd)+1)*(.00045 if G else .0006); sd=np.minimum(sd,.0035); src=np.array([np.concatenate(VV)[j] for j in rng.choice(sum(map(len,VV)),nd,p=(lambda w:w/w.sum())(np.exp(-np.linalg.norm(np.concatenate(VV)-ipb,axis=1)/.022)))]); x=p0+src@R0.T; x[:,2]=np.maximum(x[:,2],.001); u=x-ip; u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),.01); v=v0*.6+u*rng.gamma(2.,.22 if G else .16,(nd,1))+rng.normal(0,.15,(nd,3)); v[:,2]=np.abs(v[:,2])*.9
P=np.zeros((steps+1,nd,3),np.float32)
for s in range(steps+1):
    P[s]=x
    for _ in range(5):
        v[:,2]-=9.81*.001; x=x+v*.001; b=x[:,2]<sd*.3; x[b,2]=(sd*.3)[b]; f_=b&(v[:,2]<-.12); v[f_,2]*=-.32; v[f_,:2]*=.7; r_=b&~f_; v[r_,2]=0; v[r_,:2]*=.975
np.savez(f'out/{clip}_{o}sh.npz',pose=out,t0=t0,C=C,mesh=mesh,dust=P,ds=sd,dq=rng.normal(size=(nd,4)))
