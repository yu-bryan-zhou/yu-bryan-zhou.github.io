"""Exact surface normals from the mug's distance function (no facets in the reflections). normals.py mesh sc hw"""
import numpy as np,sys
from geom3 import mug_sdf
n,sc,hw=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); Z=np.load(f'mesh/{n}.npz'); V=Z['V']/sc; e=3e-4; f=lambda q: mug_sdf(q[:,0],q[:,1],q[:,2],hw)[0]; N=np.zeros_like(V)
for a in range(3): d=np.zeros(3); d[a]=e; N[:,a]=f(V+d)-f(V-d)
L=np.linalg.norm(N,axis=1,keepdims=True); N=N/np.maximum(L,1e-9)
if 'clay' in Z: N[Z['clay']>.5]=0
np.savez(f'mesh/{n}_n.npz',N=N.astype(np.float32)); print(n,len(N),'bad',(L[:,0]<1e-6).sum())
