import grade as G, json, numpy as np, cv2, os
R='/local1/bryanzhou008/3d/bench-site/twin/'
def cam(f):
    J=json.load(open(R+'cams2.json')); r,t=J['cams'][str(f)]; r=np.array(r).reshape(3,3); t=np.array(t); return r,t,-r.T@t
def proj(f,X):
    r,t,_=cam(f); Y=np.atleast_2d(np.asarray(X,float))@r.T+t; return np.c_[Y[:,0]/Y[:,2]*1620+540,Y[:,1]/Y[:,2]*1620+960],Y[:,2]
def pos(f):
    a=cv2.imread(R+f'pas/pos_{f}.exr',cv2.IMREAD_UNCHANGED).astype(np.float32); return a[...,2::-1]-4,a[...,3]>.5
def nrm(f):
    a=cv2.imread(R+f'pas/nrm_{f}.exr',cv2.IMREAD_UNCHANGED).astype(np.float32); return a[...,2::-1]*2-1,a[...,3]>.5
def depth(f): p,ok=pos(f); r,t,_=cam(f); z=(p@r.T+t)[...,2]; z[~ok]=np.nan; return z
def ids(f,key='part'):
    a=cv2.imread(R+f'pas/{key}_{f}.exr',cv2.IMREAD_UNCHANGED)[...,2::-1].astype(np.float32); d=np.round((a-.02)*8).astype(int); return d[...,0]+8*d[...,1]+64*d[...,2],json.load(open(R+f'pas/{key}.json'))
def mask(code,T,names):
    m=np.isin(code,[T[n] for n in names if n in T]).astype(np.float32); return cv2.resize(m,(m.shape[1]//2,m.shape[0]//2),interpolation=cv2.INTER_AREA)
def solo(n): return cv2.imread(R+f'pas/solo_{n}.exr',cv2.IMREAD_UNCHANGED)[...,3].astype(np.float32)
def film(f): return cv2.imread(R+f'full/{f:05d}.jpg')[...,::-1].astype(np.float32)/255
