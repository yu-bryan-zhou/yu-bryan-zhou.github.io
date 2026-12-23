"""Join mug pieces that never come apart in the simulation into one mesh, so no crack line is drawn between them.
weld.py CLIP sc hw ix iy iz seed : rebuilds the cut of geom3.mugsh, checks it against the stored pieces, writes mesh/<mesh>w.npz and out/<clip>_mugshw.npz (poses of the joined pieces)"""
import sys,math,numpy as np
from scipy.ndimage import label
from skimage.measure import marching_cubes
import geom3 as g3
from geom3 import MR,MH,HX,W,grid,mug_sdf
clip,sc,hw,ix,iy,iz,seed=sys.argv[1],*map(float,sys.argv[2:7]),int(sys.argv[7]); h=.0005
SH=dict(np.load(f'out/{clip}_mugsh.npz')); name=str(SH['mesh']); Z=np.load(f'mesh/{name}.npz'); P=SH['pose']; n=P.shape[1]
body=[next(j for j in range(i+1) if np.array_equal(P[:,i,3:],P[:,j,3:])) for i in range(n)]
rng=np.random.default_rng(seed); ax=grid((-MR-HX-.003,-MR-.003,-.002),(MR+.003,MR+.003,MH+.002),h); G=np.meshgrid(*ax,indexing='ij'); D,_=mug_sdf(*G,hw); D=D.astype(np.float32); ip=np.array([ix,iy,iz])/sc; a0=math.atan2(ip[1],ip[0])
S=[(np.array([-.006*math.cos(a0),-.006*math.sin(a0),.000]),.56),(np.array([-MR-.010,0,.050]),.80)]; Rm=MR-W/2; Pt=lambda a,z:np.array([Rm*math.cos(a),Rm*math.sin(a),z])
for k,(da,z) in enumerate([(.55,.036),(-.62,.040),(1.25,.060),(-1.30,.058),(.10,.066),(.68,.084),(-.55,.086),(1.95,.080),(-2.0,.082),(2.55,.050),(-2.6,.047),(0.0,.030)]):
    a=a0+da+rng.normal(0,.09)
    if abs((a-math.pi+math.pi)%(2*math.pi)-math.pi)<.38 and z<.082: continue
    S.append((Pt(a,z+rng.normal(0,.003)),1.))
for k in range(4): S.append((Pt(a0+rng.normal(0,.22),.006+abs(rng.normal(0,.007))),1.5))
Q=np.stack(G,-1).astype(np.float32); f1,f2=105.,240.; wob=.0030*np.stack([np.sin(Q[...,1]*f1+1.3*np.sin(Q[...,2]*f1*.8)+seed),np.sin(Q[...,2]*f1*.9+1.7*np.sin(Q[...,0]*f1)+2*seed),np.sin(Q[...,0]*f1*1.1+1.1*np.sin(Q[...,1]*f1*.7))],-1)+.0006*np.sin(Q[...,[1,2,0]]*f2+2*np.sin(Q[...,[2,0,1]]*f2*.6)); Q=(Q+wob).astype(np.float32)
dist=np.stack([np.linalg.norm(Q-p.astype(np.float32),axis=-1)*w for p,w in S],0); own=[]        # seed of every stored piece, same loop as geom3
order=np.sort(dist,0)[:2]; q=0
for i in range(len(S)):
    M=np.maximum(D,(dist[i]-np.where(dist[i]==order[0],order[1],order[0]))/2+.00008); lab,m=label(M<0)
    for k in range(1,m+1):
        if (lab==k).sum()>=150: own.append((i,np.argwhere(lab==k)[0]))
assert len(own)==n,(len(own),n)
OV,OF,nv,nf,CL,C2,ps=[],[],[],[],[],[],[]
for b in sorted(set(body)):
    mem=[i for i in range(n) if body[i]==b]; sd=sorted({own[i][0] for i in mem}); inn=dist[sd].min(0); oth=np.delete(dist,sd,0).min(0); cell=(inn-oth)/2+.00008; M=np.maximum(D,cell); lab,m=label(M<0); ks={int(lab[tuple(own[i][1])]) for i in mem}-{0}
    if len(mem)==1:      # untouched piece: copy
        vi,fi=np.r_[0,np.cumsum(Z['nv'])],np.r_[0,np.cumsum(Z['nf'])]; i=mem[0]; V=Z['V'][vi[i]:vi[i+1]]; f=Z['F'][fi[i]:fi[i+1]]; clay=Z['clay'][vi[i]:vi[i+1]]
    else:
        Ms=np.where(np.isin(lab,list(ks)+[0]),M,1e-3); V,f,_,_=marching_cubes(np.pad(Ms,1,constant_values=1e-3).astype(np.float32),0.); V=(V-1)*h+np.array([x[0] for x in ax]); f=f[:,::-1]; idx=np.clip(np.round((V-[x[0] for x in ax])/h).astype(int),0,np.array(D.shape)-1); clay=(cell[tuple(idx.T)]>D[tuple(idx.T)]-.00005).astype(np.float32); V=V*sc
        print('joined',mem,'vertices',[int(Z['nv'][i]) for i in mem],'->',len(V),'parts',label(np.isin(lab,list(ks)))[1])
    OV.append(V);OF.append(f);nv.append(len(V));nf.append(len(f));CL.append(clay);C2.append(SH['C'][mem[0]]);ps.append(P[:,mem[0]])
np.savez(f'mesh/{name}w.npz',V=np.vstack(OV),F=np.vstack(OF),nv=nv,nf=nf,clay=np.concatenate(CL)); SH.update(pose=np.stack(ps,1),C=np.array(C2),mesh=name+'w'); np.savez(f'out/{clip}_mugshw.npz',**SH); print(clip,'pieces',n,'->',len(nv))
