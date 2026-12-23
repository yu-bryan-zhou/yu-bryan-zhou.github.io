# solve light colours: film ~ tone( sum_l w_lc * L_l )
import grade as G, sys, json, numpy as np, cv2
from scipy.optimize import nnls
N=['lamp','ceilA','ceilB','ceilC','fill','hoodL','back','world']; frame=int(sys.argv[1]) if len(sys.argv)>1 else 3800
L=np.stack([G.rd(f'out/mx_{n}.exr') for n in N]); E=G.rd('out/mx_emit.exr'); H,W=L.shape[1:3]; f=cv2.imread(f'full/{frame:05d}.jpg'); f=cv2.resize(f,(W,H),interpolation=cv2.INTER_AREA)[...,::-1].astype(np.float32)/255; T=G.untone(f).astype(np.float32)
# compare on blurred cells, leaving out saturated pixels, the eggs' glints and picture edges
k=9; B=lambda i:cv2.blur(i,(k,k))[k//2::k,k//2::k]; ok=B(((f.max(2)<.965)&(f.min(2)>.02)).astype(np.float32))>.9
sd=cv2.blur((f.mean(2)-cv2.blur(f.mean(2),(k,k)))**2,(k,k))[k//2::k,k//2::k]**.5; ok&=sd<.10
A=np.stack([B(l) for l in L]); t=B(T); e=B(E); res={}; w=np.zeros((len(N),3)); wt=1/(t.mean(2)+.22)
for it in range(6):
    for c in range(3):
        m=ok; a=A[:,m,c].T*wt[m][:,None]; b=(t-e)[...,c][m]*wt[m]
        r=np.zeros(m.sum()) if it==0 else a@w[:,c]-b; s=1/np.sqrt(1+(r/.10)**2); lam=.02*np.sqrt(len(b)); reg=np.eye(len(N))*lam*a.mean(0); w[:,c]=nnls(np.r_[a*s[:,None],reg],np.r_[b*s,np.zeros(len(N))])[0]
for n,v in zip(N,w): print(f'{n:7s}',v.round(3), 'share',round(float((A[N.index(n)][ok]*v).mean()/t[ok].mean()),3))
json.dump({'w':{n:[float(max(x,0)) for x in v] for n,v in zip(N,w)}},open('mix.json','w'),indent=1)
M=(L*w[:,None,None,:]).sum(0)+E; out=G.tone(M); G.save('out/mix.png',out); pred=B(out); ff=B(f); print('mean abs err (display)',np.abs(pred-ff)[ok].mean().round(4))
