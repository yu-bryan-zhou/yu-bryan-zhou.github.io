"""v3 meshes. args: mug <name> <sc> <hw> | mugsh <name> <sc> <hw> ix iy iz seed | glass | glasssh ix iy iz seed. Writes mesh/*.npz (metres, foot centre at the origin)."""
import numpy as np,sys,math,os
from skimage.measure import marching_cubes
MR,MH,HX,HT,Z0,Z1=.041,.095,.031,.0085,.021,.079; W=.0048; FL=.0120; GS=.86
sm=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1))        # smooth union
def rbox(x,y,hx,hy,r): qx,qy=np.abs(x)-hx+r,np.abs(y)-hy+r; return np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
def handle_line(n=90):
    a=np.linspace(math.pi/2,-math.pi/2,n); c=np.c_[-(MR-.005+(HX+.005-HT/2)*np.abs(np.cos(a))**.62),(Z0+Z1)/2+(Z1-Z0-HT)/2*np.sin(a)]; d=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; s=np.linspace(0,d[-1],n); return np.c_[np.interp(s,d,c[:,0]),np.interp(s,d,c[:,1])]
def mug_sdf(X,Y,Z,hw):       # unit scale
    r=np.hypot(X,Y); foot=.0025*np.clip(1-Z/.012,0,1)**2      # slightly drawn-in foot
    out=rbox(r+foot,Z-MH/2,MR,MH/2,.0017); L=handle_line(); d=np.full(X.shape,1.)
    for p,q in zip(L[:-1:2],L[2::2]):
        e=q-p; t=np.clip(((X-p[0])*e[0]+(Z-p[1])*e[1])/(e@e),0,1); d=np.minimum(d,np.hypot(X-p[0]-t*e[0],Z-p[1]-t*e[1]))
    st=rbox(d,Y,HT/2,hw/2,.0036); st=np.where(r<MR-.0025,1.,st); body=sm(out,st,.007)
    inn=rbox(r,Z-(FL+.06),MR-W,.06,.011); lip=np.maximum(body,-inn); ring=np.hypot(r-(MR-W/2),Z-(MH-W/2))-W/2      # rounded lip
    return np.where(Z>MH-W/2,np.maximum(np.minimum(np.maximum(lip,Z-(MH-W/2)),ring),-1),lip), r
def grid(lo,hi,h): return [np.arange(a,b+h,h) for a,b in zip(lo,hi)]
def mc(F,ax,h): V,f,_,_=marching_cubes(F.astype(np.float32),0.); return V*h+np.array([a[0] for a in ax]),f[:,::-1]
def mug(name,sc,hw,h=.0005):
    ax=grid((-MR-HX-.003,-MR-.003,-.002),(MR+.003,MR+.003,MH+.002),h); G=np.meshgrid(*ax,indexing='ij'); D,_=mug_sdf(*G,hw); V,f=mc(D,ax,h); np.savez(f'mesh/{name}.npz',V=V*sc,F=f); print(name,len(V),V.min(0),V.max(0)); return D,G,ax
def mugsh(name,sc,hw,ip,seed,h=.0005):
    """ip: impact point in the mug frame (metres, unit scale). Pieces: 0 base, 1 handle, then wall pieces and chips. Also stores each piece's distance grid for the fluid solver."""
    rng=np.random.default_rng(seed); ax=grid((-MR-HX-.003,-MR-.003,-.002),(MR+.003,MR+.003,MH+.002),h); G=np.meshgrid(*ax,indexing='ij'); D,_=mug_sdf(*G,hw); D=D.astype(np.float32); ip=np.array(ip)/sc; a0=math.atan2(ip[1],ip[0])
    S=[(np.array([-.006*math.cos(a0),-.006*math.sin(a0),.000]),.56),(np.array([-MR-.010,0,.050]),.80)]      # position, weight (<1 grows the piece)
    Rm=MR-W/2; P=lambda a,z:np.array([Rm*math.cos(a),Rm*math.sin(a),z])
    for k,(da,z) in enumerate([(.55,.036),(-.62,.040),(1.25,.060),(-1.30,.058),(.10,.066),(.68,.084),(-.55,.086),(1.95,.080),(-2.0,.082),(2.55,.050),(-2.6,.047),(0.0,.030)]):
        a=a0+da+rng.normal(0,.09); 
        if abs((a-math.pi+math.pi)%(2*math.pi)-math.pi)<.38 and z<.082: continue      # leave the wall behind the handle to the handle piece
        S.append((P(a,z+rng.normal(0,.003)),1.))
    for k in range(4): S.append((P(a0+rng.normal(0,.22),.006+abs(rng.normal(0,.007))),1.5))      # chips
    Q=np.stack(G,-1).astype(np.float32); f1,f2=105.,240.; wob=.0030*np.stack([np.sin(Q[...,1]*f1+1.3*np.sin(Q[...,2]*f1*.8)+seed),np.sin(Q[...,2]*f1*.9+1.7*np.sin(Q[...,0]*f1)+2*seed),np.sin(Q[...,0]*f1*1.1+1.1*np.sin(Q[...,1]*f1*.7))],-1)+.0006*np.sin(Q[...,[1,2,0]]*f2+2*np.sin(Q[...,[2,0,1]]*f2*.6)); Q=(Q+wob).astype(np.float32)
    dist=np.stack([np.linalg.norm(Q-p.astype(np.float32),axis=-1)*w for p,w in S],0); order=np.sort(dist,0)[:2]; OV=[];OF=[];nv=[];nf=[];CL=[];SD=[];SN=[];SO=[]
    from scipy.ndimage import label
    for i in range(len(S)):
        oth=np.where(dist[i]==order[0],order[1],order[0]); cell=(dist[i]-oth)/2+.00008; M=np.maximum(D,cell); lab,n=label(M<0)
        for k in range(1,n+1):
            m=lab==k
            if m.sum()<150: continue
            ii=np.argwhere(m); a=np.maximum(ii.min(0)-4,0); b=np.minimum(ii.max(0)+5,D.shape); sl=tuple(slice(x,y) for x,y in zip(a,b)); Ms=np.where((lab[sl]==k)|(lab[sl]==0),M[sl],1e-3)
            V,f,_,_=marching_cubes(np.pad(Ms,1,constant_values=1e-3).astype(np.float32),0.); V=(V-1)*h+np.array([ax[q][a[q]] for q in range(3)]); f=f[:,::-1]
            idx=np.clip(np.round((V-[x[0] for x in ax])/h).astype(int),0,np.array(D.shape)-1); clay=(cell[tuple(idx.T)]>D[tuple(idx.T)]-.00005).astype(np.float32)
            OV.append(V*sc);OF.append(f);nv.append(len(V));nf.append(len(f));CL.append(clay); q=Ms[::2,::2,::2]*sc; SD.append(q.ravel()); SN.append(q.shape); SO.append(np.array([ax[z][a[z]] for z in range(3)])*sc)
    np.savez(f'mesh/{name}.npz',V=np.vstack(OV),F=np.vstack(OF),nv=nv,nf=nf,clay=np.concatenate(CL),sdf=np.concatenate(SD).astype(np.float32),sn=np.array(SN),so=np.array(SO),sh=2*h*sc); print(name,'pieces',len(nv),'verts',sum(nv),'largest',sorted(nv)[::-1][:20])
def spline(P,n):
    from scipy.interpolate import PchipInterpolator,CubicSpline
    P=np.array(P,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; T=np.linspace(0,t[-1],n); return CubicSpline(t,P)(T)
T_=.0011
def bowl(n=400): return spline([(.0042,.1000),(.0165,.1035),(.0305,.1145),(.0402,.1350),(.0430,.1580),(.0402,.1880),(.0342,.2250)],n)      # outer curve
def nrm(c): t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; return np.c_[t[:,1],-t[:,0]]
STEM=[(.0352,.0012),(.034,.0021),(.026,.0030),(.014,.0052),(.0066,.0100),(.0042,.0200),(.0036,.0420),(.0036,.0700),(.0039,.0880),(.0042,.1000)]
def revolve(prof,n):
    V=[];F=[];idx=[]
    for r,z in prof:
        if r<1e-7: idx.append([len(V)]*n); V.append((0,0,z))
        else: idx.append(list(range(len(V),len(V)+n))); V+=[(r*math.cos(a),r*math.sin(a),z) for a in np.arange(n)*2*math.pi/n]
    for a,b in zip(idx[:-1],idx[1:]):
        for k in range(n):
            q=[a[k],a[(k+1)%n],b[(k+1)%n],b[k]]
            for t in((q[0],q[1],q[2]),(q[0],q[2],q[3])):
                if len(set(t))==3: F.append(t)
    return np.array(V),np.array(F)
def glass_prof(nb=150):
    o=bowl(nb); i=o-nrm(o)*T_; k=(i[:,0]>.0004)&(i[:,1]>.1035); i=i[k]; e=(o[-1]+i[-1])/2; d=(o[-1]-i[-1])/2; tt=np.array([-d[1],d[0]]); lip=[e+d*math.cos(a)+tt*math.sin(a) for a in np.linspace(0,math.pi,7)[1:-1]]
    if lip[2][1]<e[1]: lip=[e+d*math.cos(a)-tt*math.sin(a) for a in np.linspace(0,math.pi,7)[1:-1]]
    return np.vstack([[(0,.0004)],[(.030,.0)],[(.0345,.0)],[(.0352,.0006)],spline(STEM,70),o[1:],lip,i[::-1],[(0,i[0][1]-.0003)]])
def glass(): V,F=revolve(glass_prof(),200); V=V*GS; np.savez('mesh/glass.npz',V=V,F=F); print('glass',len(V),V.min(0),V.max(0))
def glasssh(name,ip,seed,N=120):
    """bowl: curved wall pieces from a crack pattern in the surface's own (arc, height) coordinates; stem and foot: solid pieces"""
    from scipy.spatial import Voronoi,Delaunay
    from shapely.geometry import Polygon,box,Point,MultiPoint
    from shapely.prepared import prep
    rng=np.random.default_rng(seed); o=bowl(600); s=np.r_[0,np.cumsum(np.hypot(*np.diff(o,axis=0).T))]; nn=nrm(o); s0=.0035; S1=s[-1]; R=lambda q:np.interp(q,s,o[:,0]); Rr=.040; per=2*math.pi*Rr; ip=np.array(ip)/GS; a0=math.atan2(ip[1],ip[0])
    j=np.argmin(np.hypot(o[:,0]-np.hypot(ip[0],ip[1]),o[:,1]-ip[2])); c=np.array([a0*Rr,s[j]]); pts=[]
    nr=13; rays=np.sort(rng.uniform(0,2*math.pi,nr)); rad=.004
    while rad<.16:       # rings of pieces round the impact point, larger outwards
        m=max(5,int(2*math.pi*rad/(rad*.62+.004))); ph=rng.uniform(0,6.28)
        for k in range(m): t=ph+2*math.pi*k/m+rng.normal(0,.22); q=rad*rng.uniform(.8,1.22); pts.append(c+q*np.array([math.cos(t),math.sin(t)]))
        rad*=1.55
    pts=np.array(pts); pts[:,0]=(pts[:,0]+per/2)%per-per/2; pts=pts[(pts[:,1]>s0-.004)&(pts[:,1]<S1+.004)]
    A=np.vstack([pts+[k*per,0] for k in(-1,0,1)]); A=np.vstack([A,A*[1,-1]+[0,2*s0],A*[1,-1]+[0,2*S1]]); vor=Voronoi(A); OV=[];OF=[];nv=[];nf=[];ED=[]
    hh=.0016
    def edge(a_,b_):     # shared cracks are bent the same way in both neighbours
        if tuple(a_)>tuple(b_): return edge(b_,a_)[::-1]
        L=np.hypot(*(b_-a_)); k=max(2,int(L/hh)); t=np.linspace(0,1,k+1)[:,None]; e=(b_-a_)/max(L,1e-9); key=int(abs((a_[1]+b_[1])*1e6+round(math.cos((a_[0]+b_[0])/2/Rr)*1e5)))%99991; g=np.random.default_rng(key); return a_+(b_-a_)*t+np.array([-e[1],e[0]])*(np.sin(math.pi*t)*g.normal(0,.05)*L+np.sin(2*math.pi*t)*g.normal(0,.03)*L)
    for i in range(len(pts)):
        k=i+len(pts); reg=vor.regions[vor.point_region[k]]
        if -1 in reg or len(reg)<3: continue
        poly=vor.vertices[reg]; ring_=np.vstack([edge(poly[q],poly[(q+1)%len(poly)])[:-1] for q in range(len(poly))]); ring_[:,1]=np.clip(ring_[:,1],s0,S1); pg=Polygon(ring_)
        if not pg.is_valid or pg.area<2e-6: continue
        b=pg.bounds; gx,gy=np.meshgrid(np.arange(b[0],b[2],hh),np.arange(b[1],b[3],hh*.9)); gx=gx+(np.arange(gx.shape[0])%2)[:,None]*hh/2; IP=np.c_[gx.ravel(),gy.ravel()]; ins=prep(pg.buffer(-hh*.55)); IP=IP[[ins.contains(Point(p)) for p in IP]] if len(IP) else IP
        U=np.vstack([ring_,IP]); tri=Delaunay(U).simplices; cen=U[tri].mean(1); pp=prep(pg); tri=tri[[pp.contains(Point(p)) for p in cen]]; m=len(ring_)
        def P3(u,off): r=np.interp(u[:,1],s,o[:,0])+np.interp(u[:,1],s,nn[:,0])*off; z=np.interp(u[:,1],s,o[:,1])+np.interp(u[:,1],s,nn[:,1])*off; a=u[:,0]/Rr; return np.c_[r*np.cos(a),r*np.sin(a),z]
        VO,VI=P3(U,0.),P3(U,-T_); f0=tri; q=VO[f0]; fl=np.einsum('ij,ij->i',np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),q.mean(1)*[1,1,0])<0; f0=np.where(fl[:,None],f0[:,::-1],f0); n0=len(U); bd=np.arange(m)
        ccw=Polygon(ring_).exterior.is_ccw; a_,b_=bd,np.roll(bd,-1); a_,b_=(a_,b_) if ccw else (b_,a_); side=np.vstack([np.c_[a_,a_+n0,b_+n0],np.c_[a_,b_+n0,b_]]); OV.append(np.vstack([VO,VI])); OF.append(np.vstack([f0,f0[:,::-1]+n0,side])); nv.append(2*n0); nf.append(len(OF[-1]))
    nb=len(nv)
    # stem and foot: SDF cut like the mug
    h=.0004; ax=grid((-.037,-.037,-.001),(.037,.037,.1055),h); X,Y,Z=np.meshgrid(*ax,indexing='ij'); r=np.hypot(X,Y); pf=spline(STEM,300); rz=np.interp(Z,pf[:,1],pf[:,0]); D=np.maximum(np.maximum((r-rz)*.55,-Z),Z-.1030); D=np.minimum(D,np.maximum(r-.0345,np.abs(Z-.0008)-.0008))
    SD=[(0,0,.094),(0,0,.070),(.001,0,.043),(0,.001,.016)]+[(.026*math.cos(a),.026*math.sin(a),.001) for a in np.sort(rng.uniform(0,6.28,6))]; Q=np.stack([X+.0016*np.sin(Y*260+Z*90),Y+.0016*np.sin(X*240+1),Z+.003*np.sin(X*320)+.45*(X*.6+Y*.4)],-1); dist=np.stack([np.linalg.norm(Q-np.array(q),axis=-1) for q in SD]); od=np.sort(dist,0)[:2]
    for i in range(len(SD)):
        M=np.maximum(D,(dist[i]-np.where(dist[i]==od[0],od[1],od[0]))/2)
        if (M<0).sum()<30: continue
        ii=np.argwhere(M<0); a=np.maximum(ii.min(0)-2,0); b=ii.max(0)+3; Ms=np.pad(M[tuple(slice(x,y) for x,y in zip(a,b))],1,constant_values=1e-3); V,f,_,_=marching_cubes(Ms.astype(np.float32),0.); V=(V-1)*h+np.array([ax[q][a[q]] for q in range(3)]); OV.append(V);OF.append(f[:,::-1]);nv.append(len(V));nf.append(len(f))
    np.savez(f'mesh/{name}.npz',V=np.vstack(OV)*GS,F=np.vstack(OF),nv=nv,nf=nf,nbowl=nb); print(name,'bowl pieces',nb,'solid',len(nv)-nb,'verts',sum(nv))
if __name__=='__main__':
    a=sys.argv[1:]
    if a[0]=='mug': mug(a[1],float(a[2]),float(a[3]))
    if a[0]=='mugsh': mugsh(a[1],float(a[2]),float(a[3]),[float(x) for x in a[4:7]],int(a[7]))
    if a[0]=='glass': glass()
    if a[0]=='glasssh': glasssh(a[1],[float(x) for x in a[2:5]],int(a[5]))
