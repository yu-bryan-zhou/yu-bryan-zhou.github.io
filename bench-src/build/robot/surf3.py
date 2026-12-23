"""Surface of the coffee: particles + thin layer + separate drops -> one closed mesh per frame.  surf3.py CLIP f0:f1 [worker nworkers]
Particles: smoothed density on a 1 mm grid, corrected next to solids so the liquid meets the walls. Thin layer: height field. Smooth union, then surface extraction with Warp."""
import warp as wp,numpy as np,sys,os,math,time
import coffee as Cf
from coffee import *
from scipy.ndimage import gaussian_filter,label,distance_transform_edt,binary_dilation
hs=1.0e-3; ISO=.42
@wp.kernel
def s_dep(o:vec3,h_:float,nx:int,ny:int,nz:int,x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),w:wp.array(dtype=float),d:wp.array3d(dtype=float),vv:wp.array3d(dtype=vec3)):
    t=wp.tid(); y=(x[t]-o)/h_; i=int(y[0]); j=int(y[1]); k=int(y[2])
    if i<2 or j<2 or k<2 or i>=nx-3 or j>=ny-3 or k>=nz-3: return
    r=y-vec3(float(i)+0.5,float(j)+0.5,float(k)+0.5)
    for di in range(-1,2):
        for dj in range(-1,2):
            for dk in range(-1,2):
                c=w[t]*bs(r[0]-float(di))*bs(r[1]-float(dj))*bs(r[2]-float(dk)); wp.atomic_add(d,i+di,j+dj,k+dk,c); wp.atomic_add(vv,i+di,j+dj,k+dk,v[t]*c)
@wp.kernel
def s_blur(a:wp.array3d(dtype=float),b:wp.array3d(dtype=float),ax:int):
    i,j,k=wp.tid(); di=int(ax==0); dj=int(ax==1); dk=int(ax==2)
    if i<2 or j<2 or k<2 or i>=a.shape[0]-2 or j>=a.shape[1]-2 or k>=a.shape[2]-2: b[i,j,k]=0.0; return
    b[i,j,k]=0.0625*(a[i-2*di,j-2*dj,k-2*dk]+a[i+2*di,j+2*dj,k+2*dk])+0.25*(a[i-di,j-dj,k-dk]+a[i+di,j+dj,k+dk])+0.375*a[i,j,k]
@wp.kernel
def s_blurv(a:wp.array3d(dtype=vec3),b:wp.array3d(dtype=vec3),ax:int):
    i,j,k=wp.tid(); di=int(ax==0); dj=int(ax==1); dk=int(ax==2)
    if i<1 or j<1 or k<1 or i>=a.shape[0]-1 or j>=a.shape[1]-1 or k>=a.shape[2]-1: b[i,j,k]=vec3(0.0,0.0,0.0); return
    b[i,j,k]=0.25*(a[i-di,j-dj,k-dk]+a[i+di,j+dj,k+dk])+0.5*a[i,j,k]
@wp.kernel
def s_open(o:vec3,h_:float,s:Sol,op:wp.array3d(dtype=float),sd:wp.array3d(dtype=float)):
    i,j,k=wp.tid(); x=o+vec3(float(i)+0.5,float(j)+0.5,float(k)+0.5)*h_; q=solid(s,x)[0]; sd[i,j,k]=q; op[i,j,k]=wp.clamp(0.5+q/h_,0.0,1.0)
@wp.kernel
def s_phi(o:vec3,h_:float,s:Sol,d:wp.array3d(dtype=float),op:wp.array3d(dtype=float),sd:wp.array3d(dtype=float),hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),phi:wp.array3d(dtype=float),scale:float,iso:float,off:float):
    i,j,k=wp.tid(); x=o+vec3(float(i)+0.5,float(j)+0.5,float(k)+0.5)*h_; e=d[i,j,k]/wp.max(op[i,j,k],0.22); a=(iso-e)*scale      # >0 outside the liquid
    a=wp.max(a,-0.9*h_-sd[i,j,k])                          # never more than 1 mm into a solid
    a=wp.clamp(a,-3.0*h_,3.0*h_)
    u=(x[0]-s.fox)/s.fd-0.5; w=(x[1]-s.foy)/s.fd-0.5; ii=int(wp.floor(u)); jj=int(wp.floor(w)); fa=u-float(ii); fb=w-float(jj); f=3.0*h_
    if ii>=0 and jj>=0 and ii<hf.shape[0]-1 and jj<hf.shape[1]-1:
        q=(1.0-fa)*((1.0-fb)*hf[ii,jj]+fb*hf[ii,jj+1])+fa*((1.0-fb)*hf[ii+1,jj]+fb*hf[ii+1,jj+1]); bb=bed[int(u+0.5),int(w+0.5)]; f=wp.clamp((x[2]-bb-q),-3.0*h_,3.0*h_)
    kk=1.6*h_; m=wp.max(kk-wp.abs(a-f),0.0)/kk; r_=wp.min(a,f)-m*m*kk*0.25
    if s.glass==1:      # the wine glass is clear: nothing may be drawn inside its foot and stem, or where it will stand later
        gx=x[0]-s.gp[0]; gy=x[1]-s.gp[1]; rr=wp.sqrt(gx*gx+gy*gy)
        if rr<0.0318: r_=wp.max(r_,wp.max((foot_r(x[2])-rr)*0.7,-x[2]) if rr>0.0045 else 3.0*h_)
    phi[i,j,k]=r_
@wp.kernel
def s_samp(o:vec3,h_:float,p:wp.array(dtype=vec3),d:wp.array3d(dtype=float),vv:wp.array3d(dtype=vec3),r:wp.array(dtype=vec3)):
    t=wp.tid(); y=(p[t]-o)/h_; i=int(y[0]); j=int(y[1]); k=int(y[2]); m=0.0; a=vec3(0.0,0.0,0.0)
    if i<1 or j<1 or k<1 or i>=d.shape[0]-1 or j>=d.shape[1]-1 or k>=d.shape[2]-1: return
    for di in range(-1,2):
        for dj in range(-1,2):
            for dk in range(-1,2): m+=d[i+di,j+dj,k+dk]; a+=vv[i+di,j+dj,k+dk]
    if m>1e-4: r[t]=a/m
def taubin(V,F,n=6,lam=.5,mu=-.53,fix=None):
    from scipy.sparse import coo_matrix,diags
    N=len(V); e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); e=np.vstack([e,e[:,::-1]]); A=coo_matrix((np.ones(len(e),np.float32),(e[:,0],e[:,1])),shape=(N,N)).tocsr(); A.data[:]=1.; A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    for _ in range(n):
        for w in(lam,mu): d=(A@V-V)*w; d=d if fix is None else d*fix[:,None]; V=V+d
    return V
def film(hf,bed,X,Y,S):
    """Height of the thin layer for drawing: outline rounded over about 3 mm, and a round rim instead of cell steps. Obstacles (glass foot, coasters) count as wet for the outline, so the liquid meets them without a gap."""
    g=hf-HS; m=g>2.0e-4; ob=bed>6e-4
    if not m.any(): return np.full_like(g,-3e-4)
    lb,nl=label(m); ar=np.bincount(lb.ravel()); small=m&(ar[lb]<170); big=m&~small
    def sd(M): return distance_transform_edt(M)-distance_transform_edt(~M)
    def outline(M,sg):
        if not M.any(): return np.full(g.shape,-9.)
        M2=M|(ob&binary_dilation(M,iterations=4)); return gaussian_filter(np.clip(sd(M2),-12,12),sg)
    ph=np.maximum(outline(big,3.4),outline(small,1.0)); w=gaussian_filter(m.astype(float),1.6); ge=gaussian_filter(np.where(m,g,0.),1.6)/np.maximum(w,1e-3); near=m|(ob==0)
    x_=np.clip(ph/4.2,0,1); rim=np.clip(1-(1-x_)**2,0,1)**.72; he=np.where((ph>0)&(w>.02),ge*rim,-3e-4+0*g); he=np.where((he>0)&(he<2e-4),2e-4,he)
    he=np.where(ob&~m&(ph>0)&(g<=2e-4),-3e-4,he)      # a dry obstacle stays dry
    he=np.minimum(he,9e-3); return np.where((np.hypot(X-S.s.gp[0],Y-S.s.gp[1])<.0125)&(S.s.glass==1),-3e-4,he)
def main():
    clip=sys.argv[1]; a,b=(int(q) for q in sys.argv[2].split(':')); wk,nw=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1); S=Scene(clip); out=f'out/{clip}_surf'; os.makedirs(out,exist_ok=True); s=S.at(0.); s.fox,s.foy=FO; s.fd=FD; s.usefilm=0; bed,X,Y=bed_of(S); s.ft=wp.array(bed,dtype=float,ndim=2,device=dev); Bd=wp.array(bed,dtype=float,ndim=2,device=dev); mc=None
    for f in range(a+wk,b,nw):
        fp=f'out/{clip}_fl/{f:04d}.npz'
        if not os.path.exists(fp): continue
        Z=np.load(fp); t=float(Z['t']); T=time.time(); x=Z['x']; v=Z['v'].astype(np.float32); mul=Z['mul'].astype(np.float32); pv=float(Z['pv']); hf=Z['hf'].astype(np.float32); s=S.at(t); s.usefilm=0; m=mul<1.5; dr=np.c_[x[~m],mul[~m]*pv]; dv=v[~m]; xx=x[m]; vv=v[m]
        # film: light smoothing, precursor layer removed, dry stone pushed below the surface so the rim is a clean curve
        he=film(hf,bed,X,Y,S); wetm=he>0
        be=Z['beads']; 
        if len(be): i=np.clip(((be[:,0]-FO[0])/FD).astype(int),0,FN[0]-1); j=np.clip(((be[:,1]-FO[1])/FD).astype(int),0,FN[1]-1); be=be[he[i,j]<0]
        gn=np.array(S.fr[min(int(round(t/.005)),len(S.fr)-1)]['glass']); gz=np.array(S.fr[-1]['glass'])
        if len(be) and np.abs(gn-gz)[:3].max()>1e-3: be=be[np.hypot(be[:,0]-gz[0],be[:,1]-gz[1])>.032]      # the glass is still moving: no drops where its foot will be
        lo=np.array([9.,9.,-2*hs]); hi=np.array([-9.,-9.,.0085]); 
        if wetm.any(): i,j=np.nonzero(wetm); lo[:2]=[FO[0]+i.min()*FD,FO[1]+j.min()*FD]; hi[:2]=[FO[0]+i.max()*FD,FO[1]+j.max()*FD]
        if len(xx): lo[:2]=np.minimum(lo[:2],np.percentile(xx[:,:2],.02,axis=0)); hi=np.maximum(hi,np.percentile(xx,99.98,axis=0))
        lo[:2]=np.maximum(lo[:2],[-.30,-.36]); hi[:2]=np.minimum(hi[:2],[.60,.44])
        if hi[0]<=lo[0]: np.savez(f'{out}/{f:04d}.npz',V=np.zeros((0,3),np.float32),F=np.zeros((0,3),np.int32),vel=np.zeros((0,3),np.float32),drop=dr.astype(np.float32),dvel=dv,bead=be.astype(np.float32)); continue
        lo[:2]-=8*hs; hi+=8*hs; lo[2]=-4*hs; k0=np.floor(lo/hs).astype(int); n=np.ceil((hi-k0*hs)/hs).astype(int)+1; o=vec3(*[float(q) for q in k0*hs]); nx,ny,nz=[int(q) for q in n]; z3=lambda:wp.zeros((nx,ny,nz),dtype=float,device=dev); d=z3(); tm=z3(); op=z3(); sd=z3(); V3=wp.zeros((nx,ny,nz),dtype=vec3,device=dev); V4=wp.zeros((nx,ny,nz),dtype=vec3,device=dev); run=lambda k,dim,inp:wp.launch(k,dim=dim,inputs=inp,device=dev)
        if len(xx): run(s_dep,len(xx),[o,hs,nx,ny,nz,wp.array(xx,dtype=vec3,device=dev),wp.array(vv,dtype=vec3,device=dev),wp.full(len(xx),pv/hs**3,dtype=float,device=dev),d,V3])
        run(s_open,(nx,ny,nz),[o,hs,s,op,sd]); dr0=wp.clone(d); vr=wp.clone(V3)
        for ax in(0,1,2,0,1,2): run(s_blur,(nx,ny,nz),[d,tm,ax]); d,tm=tm,d; run(s_blur,(nx,ny,nz),[op,tm,ax]); op,tm=tm,op
        ph=z3(); run(s_phi,(nx,ny,nz),[o,hs,s,d,op,sd,wp.array(he.astype(np.float32),dtype=float,ndim=2,device=dev),Bd,ph,3.0*hs,ISO,0.]); mc=wp.MarchingCubes(nx,ny,nz,max_verts=int(6e6),max_tris=int(1.2e7),device=dev); mc.surface(ph,0.); V=mc.verts.numpy(); F=mc.indices.numpy().reshape(-1,3)
        if len(F)==0: V=np.zeros((0,3)); F=np.zeros((0,3),int)
        else: V=V*hs+k0*hs+.5*hs
        # drop specks
        if len(F):
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
            nc,lb=cc(coo_matrix((np.ones(len(F)*2,np.int8),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),shape=(len(V),len(V))),directed=False); cn=np.bincount(lb); kp=cn[lb]>=26; mp=np.cumsum(kp)-1; F=mp[F[kp[F[:,0]]]]; V=V[kp]
            V=taubin(V,F,12)
            V[:,2]=np.maximum(V[:,2],-6e-4)
            R=wp.zeros(len(V),dtype=vec3,device=dev); run(s_samp,len(V),[o,hs,wp.array(V.astype(np.float32),dtype=vec3,device=dev),dr0,vr,R]); vel=R.numpy(); fu=Z['fu']; fv=Z['fv']; i=np.clip(((V[:,0]-FO[0])/FD).astype(int),0,FN[0]-1); j=np.clip(((V[:,1]-FO[1])/FD).astype(int),0,FN[1]-1); lw=(np.abs(vel).sum(1)==0)&(V[:,2]<.012); vel[lw,0]=fu[i,j][lw]; vel[lw,1]=fv[i,j][lw]
        else: vel=np.zeros((0,3))
        np.savez(f'{out}/{f:04d}.npz',V=V.astype(np.float32),F=F.astype(np.int32),vel=vel.astype(np.float32),drop=dr.astype(np.float32),dvel=dv.astype(np.float32),bead=be.astype(np.float32))
        if (f-a)%10==0 or nw==1: print(clip,f,'verts',len(V),'tris',len(F),'grid',nx,ny,nz,'drops',len(dr),'beads',len(be),'%.1fs'%(time.time()-T),flush=True)
    print(clip,'SURFDONE',wk,flush=True)
main()
