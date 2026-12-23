"""Sixteen skill segments on the kitchen film and its aligned 3D reconstruction. seg(name,i,tile) -> float RGB 1440x810x3"""
import json, functools, numpy as np, cv2, os
import pp, grade as G, defs
from lab import *
W,H_,K=810,1440,.75; N=78; NIN=60; F0=3800
C1=lambda f:functools.lru_cache(None)(f)
def rs(im,w=W,h=H_): return cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
@functools.lru_cache(8)
def film(f): return rs(pp.film(f))
@functools.lru_cache(4)
def still(n): return G.comp(f'pas/{n}.exr').astype(np.float32)
@functools.lru_cache(2)
def shot(n,i): return G.comp(f'shots/{n}/{i:04d}.exr').astype(np.float32)
@functools.lru_cache(1)
def POS(): return pp.pos(F0)
@functools.lru_cache(1)
def DEP(): return pp.depth(F0).astype(np.float32)
@functools.lru_cache(1)
def PART(): return pp.ids(F0)
@functools.lru_cache(None)
def vis(*n): c,T=PART(); return rs(pp.mask(c,T,n))
@functools.lru_cache(None)
def amo(n): return rs(pp.solo(n))
@functools.lru_cache(1)
def MAT(): 
    a=cv2.imread('pas/mat_3800.exr',cv2.IMREAD_UNCHANGED)[...,2::-1].astype(np.float32); d=np.round((a-.02)*8).astype(int); return d[...,0]+8*d[...,1]+64*d[...,2],json.load(open('pas/mat_3800.json'))
@functools.lru_cache(None)
def mvis(*n): c,T=MAT(); m=np.isin(c,[T[q] for q in n if q in T]).astype(np.float32); return rs(m)
def P(X,f=F0): return pp.proj(f,np.asarray(X,float)/1000)[0]*K
def outcam(S):
    R=np.array(S[0]).reshape(3,3); C=np.array(S[1]); f=S[2]*H_/1920
    def q(X): Y=(np.atleast_2d(np.asarray(X,float))-C)@R.T; z=np.where(np.abs(Y[:,2])<1e-6,1e-6,Y[:,2]); return np.c_[Y[:,0]/z*f+W/2,Y[:,1]/z*f+H_/2],Y[:,2]
    return q
@functools.lru_cache(None)
def SH(n): return json.load(open(f'shots/{n}.json'))
@functools.lru_cache(1)
def PATH(): J=json.load(open('cams2.json')); k=sorted(map(int,J['cams'])); return np.array(k),np.array([pp.cam(f)[2] for f in k]),np.array([pp.cam(f)[0] for f in k])
COL=dict(cooker='#5AA9FF',saucepan='#FFB454',pan='#FF7B6B',eggs='#FFE14D',sauce='#C792EA',olive='#4ADE80',redjar='#FF5D8F',soy='#7DD3FC',bbq='#FF9F43',teal='#2DD4BF',mill='#A3E635',oil='#D6E84A',gold='#F5C542',pepper='#93A4BD',knob='#B8C1CC',grate='#8B95A3',burner='#F97316',griddle='#8B7CF6',salt='#A5B4FC',green='#34D399',plug='#E2E8F0',outlet='#E2E8F0')
AMB=H('#FFC857'); CY=H('#5BE7F5'); WHT=(255,255,255); TEAL=H('#5AD1C4')
NONAME=False
def name(o,t,i,tile):
    if tile or NONAME: return
    o.text((30,H_-46),t,48,w=640,anchor='ls',shadow=1.)
def shade(b,tile,h=190,a=.62):
    if tile: return b
    g=np.clip((np.arange(H_)-(H_-h))/h,0,1)[:,None,None]**1.4*a; return b*(1-g)
def wipe(a,b,i,t0=3,t1=30):
    """b replaces a from left to right; returns image and the x of the edge"""
    x=-20+(W+40)*ease((i-t0)/(t1-t0)); m=np.clip(x-np.arange(W)-.5+.5,0,1)[None,:,None]; return a*(1-m)+b*m,x
def edge(o,x):
    if -10<x<W+10: o.line([(x,-5),(x,H_+5)],WHT,3.2,.95,halo=2,caps=False)
def gray(b,k=.0,g=1.): l=(b@np.array([.299,.587,.114],np.float32))[...,None]; return (b*k+l*(1-k))*g
# ---------------------------------------------------------------- 0 input
def s_input(i,tile=False):
    o=Ov(W,H_); b=shade(film(F0-NIN+1+i),tile); name(o,'Input video',i,tile); return o.over(b)
# ---------------------------------------------------------------- 1 intrinsics, 2 pose
def plate(b,quad,img,a=1.):
    q=np.float32(quad); s=max(np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[1])*9/16)/img.shape[1]; k=min(1.,max(.06,s*1.35)); im=cv2.resize(img,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<.98 else img
    h,w=im.shape[:2]; M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),q*2); wi=cv2.warpPerspective(im,M,(W*2,H_*2),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); m=cv2.warpPerspective(np.ones((h,w),np.float32),M,(W*2,H_*2),flags=cv2.INTER_LINEAR); m=(m>.5).astype(np.float32); wi=cv2.resize(wi*m[...,None],(W,H_),interpolation=cv2.INTER_AREA); m=cv2.resize(m,(W,H_),interpolation=cv2.INTER_AREA)*a; return b*(1-m[...,None])+wi*a
def frustum(f,d): 
    R,t,C=pp.cam(f); c=(np.array([[0,0],[1080,0],[1080,1920],[0,1920]],float)-[540,960])/1620*d; return C,C+np.c_[c,np.full(4,d)]@R,C+np.array([0,0,d])@R,R
def phone(o,q,f,a):
    R,t,C=pp.cam(f); x0,x1,y0,y1,z0,z1=-.018,.054,-.018,.130,-.010,-.001; V=np.array([[x,y,z] for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]); p,z=q(C+V@R)
    if z.min()<.12: return
    hull=cv2.convexHull(np.float32(p))[:,0]; o.poly(hull,(18,20,25),.96*a); o.poly(p[:4],(34,38,46),.98*a); o.line(p[:4],(150,160,175),2.2,a,close=True); o.line(hull,(215,222,232),2.6,a,close=True)
def s_intrinsics(i,tile=False):
    k=1.9 if tile else 1.; S=SH('A')[i]; b=shot('A',i); q=outcam(S); C,cor,pc,R=frustum(F0,.30); img=pp.film(F0); p,z=q(cor); o=Ov(W,H_,k); u=ease((i-10)/26)
    pos,ok=POS(); hit=np.array([pos[6,6],pos[6,1073],pos[1913,1073],pos[1913,6]]); hp,hz=q(hit)
    for j in range(4): o.line([p[j],hp[j]],AMB,2.2,.55*u,dash=(9,9))
    edgepts=[]
    for a_,b_ in (((6,6),(6,1073)),((6,1073),(1913,1073)),((1913,1073),(1913,6)),((1913,6),(6,6))):
        for t in np.linspace(0,1,40,endpoint=False): y=int(a_[0]+(b_[0]-a_[0])*t); x=int(a_[1]+(b_[1]-a_[1])*t); edgepts.append(pos[y,x])
    o1=Ov(W,H_,k); ep,_=q(np.array(edgepts)); o1.line(ep,AMB,2.4,.35*u,close=True); b=o1.over(b); b=o.over(b); b=plate(b,p,img); o=Ov(W,H_,k)
    o.line(p,WHT,3.2,.25+.75*u,close=True); a,za=q(C)
    if za[0]>.10:
        for j in range(4): o.line([a[0],p[j]],AMB,3.6,u,halo=1.4)
        pcp,_=q(pc); o.line([a[0],pcp[0]],CY,4,u,halo=1.6,dash=(12,8)); phone(o,q,F0,ease((i-24)/12)); c0=pcp[0]; o.disc(c0,6.5,CY,u,ring=(8,10,14),rw=2.5)
        if not tile:
            m=a[0]*.55+pcp[0]*.45; x1=W-24; R_,t_,Cc=pp.cam(F0); low=q(Cc+np.array([[.054,.130,-.01],[-.018,.130,-.01]])@R_)[0][:,1].max()
            t2=pop(i,40); y2=min(p[0:2,1].min()-64,c0[1]-200); o.line([c0,(c0[0],y2+22)],CY,2.8,t2,halo=1.4); o.chip((max(170,min(c0[0],x1-160)),y2),'c = (540, 960)',CY,a=t2)
            t1=pop(i,47); y1=low+66; o.line([m,(m[0],y1)],CY,2.8,t1,halo=1.4); o.chip((x1,y1),'f = 1620 px',CY,anchor='rm',a=t1)
            t3=pop(i,54); o.chip((x1,y1+64),'FOV 36.9° × 61.3°',AMB,anchor='rm',a=t3)
    b=shade(b,tile); name(o,'Camera intrinsics',i,tile); return o.over(b)
@functools.lru_cache(1)
def turbo():
    X=np.array([H('#3FE0FF'),H('#8FA2FF'),H('#FF6FC8')],float); t=np.linspace(0,1,256); return np.stack([np.interp(t,[0,.5,1],X[:,k]) for k in range(3)],1).astype(int)
def s_pose(i,tile=False):
    k=1.7 if tile else 1.; S=SH('A')[N+i]; b=shot('A',N+i); q=outcam(S); f,C,R=PATH(); o=Ov(W,H_,k); T=turbo(); n=len(f); u=ease((i-6)/54); m=max(2,int(n*u)); p,z=q(C); brk=int(np.where(np.diff(f)>500)[0][0])+1
    a0=1-ease(i/9)
    if a0>0:
        C_,cor,pc,_=frustum(F0,.30); pq,_=q(cor); b=plate(b,pq,pp.film(F0),a0); a_,_=q(C_)
        for j in range(4): o.line([a_[0],pq[j]],AMB,3.6,a0,halo=1.4)
        o.line(pq,WHT,3.2,a0,close=True)
    ax,_=q(np.array([[0,0,0],[.30,0,0],[0,-.30,0],[0,0,.30]])); ta=pop(i,4)
    for j,cc in ((1,'#FF5A5A'),(2,'#58D68D'),(3,'#5B9BFF')): o.arrow(ax[0],ax[0]+(ax[j]-ax[0])*ta,H(cc),5,ta,head=20,halo=1.8)
    for a_,b_ in ((0,min(m,brk)),(brk,m)):
        st=8
        for j in range(a_,b_-1,st): e=min(j+st,b_-1); o.line(p[j:e+1],tuple(T[int(255*j/n)]),4.6,1.,halo=1.2 if not tile else .8)
    def fr(j,d,c,w,a=1.,h=0):
        cc=(np.array([[0,0],[1080,0],[1080,1920],[0,1920]],float)-[540,960])/1620*d; w3=C[j]+np.c_[cc,np.full(4,d)]@R[j]; pw,_=q(np.vstack([C[j],w3])); o.poly(pw[1:],c,.16*a)
        for v in range(1,5): o.line([pw[0],pw[v]],c,w,a,halo=h)
        o.line(pw[1:],c,w,a,close=True,halo=h)
    for j in (list(range(0,brk,24))+list(range(brk+60,n,190)) if not tile else list(range(0,brk,55))+list(range(brk+60,n,520))):
        if j<m: fr(j,.055 if not tile else .08,tuple(T[int(255*j/n)]),2.2,.9)
    if u>0: fr(m-1,.12,WHT,3.4,1.,1.2)
    if not tile:
        for j,t,cc in ((1,'x','#FF8A8A'),(2,'y','#7BE3A6'),(3,'z','#8BB8FF')): v=ax[j]-ax[0]; v/=np.linalg.norm(v); o.text(ax[j]+v*22,t,40,H(cc),650,'mm',ta,shadow=.8)
        c=C[m-1]; o.chip((W-24,96),'2,405 camera poses',AMB,anchor='rm',a=pop(i,8)); o.chip((W-24,158),f't = ({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f}) m'.replace('-','−'),None,anchor='rm',a=pop(i,14))
    b=shade(b,tile); name(o,'Camera pose',i,tile); return o.over(b)
# ---------------------------------------------------------------- 3 depth, 4 normals
@functools.lru_cache(2)
def depthimg(iso=True,lo=.45,hi=1.14):
    import matplotlib; cm=matplotlib.colormaps['Spectral_r']; d=DEP(); q=np.nan_to_num((d-lo)/(hi-lo),nan=1.); im=cm(1-np.clip(q,0,1))[...,:3].astype(np.float32)
    if iso:
        d2=cv2.GaussianBlur(np.nan_to_num(d,nan=2.),(0,0),1.6); gx,gy=cv2.Sobel(d2,cv2.CV_32F,1,0,ksize=3)/8,cv2.Sobel(d2,cv2.CV_32F,0,1,ksize=3)/8; g=np.hypot(gx,gy); t=d2/.05; r=np.abs(t-np.round(t))*.05/np.maximum(g,1e-6); mj=(np.round(t)%2==0); a=np.clip(1.7-r,0,1)*np.where(mj,.62,.26)*(g<.006)*(g>1e-5); im=im*(1-a[...,None])+a[...,None]
    return rs(im)
def s_depth(i,tile=False):
    k=2. if tile else 1.; f=film(F0); D=depthimg() if not tile else depthimg(False,.56,1.08); b,x=(D,9e9) if tile else wipe(f,D,i); o=Ov(W,H_,k)
    if tile: return b
    b=shade(b,tile); edge(o,x); d=DEP()
    for j,(u,v,ax,ay,an) in enumerate(((388,360,0,0,'mm'),(300,770,0,0,'mm'),(640,110,0,0,'mm'),(155,1010,0,0,'mm'))):
        z=float(np.nanmedian(d[int(v/K)-4:int(v/K)+5,int(u/K)-4:int(u/K)+5])); t=pop(i,30+5*j); o.disc((u,v),6.5,WHT,t,ring=(8,10,14),rw=3); o.chip((u,v-40),f'{z:.2f} m',None,a=t)
    import matplotlib; cm=matplotlib.colormaps['Spectral_r']; t=pop(i,26); x0,x1,y=430,W-34,H_-70
    for j in range(120): u=j/119; xx=x0+(x1-x0)*u; o.line([(xx,y-9),(xx,y+9)],tuple(int(255*c) for c in cm(1-u)[:3]),3.6,t,caps=False)
    o.text((x0,y+34),'0.45 m',32,w=560,anchor='lm',a=t,shadow=1.); o.text((x1,y+34),'1.14 m',32,w=560,anchor='rm',a=t,shadow=1.); name(o,'Depth',i,tile); return o.over(b)
@functools.lru_cache(1)
def nrmimg():
    n,ok=pp.nrm(F0); R,t,C=pp.cam(F0); c=n@R.T; v=np.stack([c[...,0],-c[...,1],-c[...,2]],-1)*.5+.5; v[~ok]=.5; return rs(v.astype(np.float32))
@functools.lru_cache(1)
def narrows():
    n,ok=pp.nrm(F0); pos,_=POS(); c,T=PART(); c=c[::2,::2]; skip=[T[k] for k in ('eggs','plug')]; out=[]
    st=118
    for v in range(70,1900,st):
        for u in range(60 if (v//st)%2 else 60+st//2,1070,st):
            w=n[v-6:v+7,u-6:u+7].reshape(-1,3); m=w.mean(0); L=np.linalg.norm(m)
            if L<.985: continue
            X=pos[v,u]; a=pp.proj(F0,X)[0][0]*K; e=pp.proj(F0,X+m/L*.052)[0][0]*K; out.append((a,e))
    return out
def s_normals(i,tile=False):
    k=1.7 if tile else 1.; Nm=nrmimg(); b,x=(Nm,9e9) if tile else wipe(depthimg(),Nm,i); o=Ov(W,H_,k); b=shade(b,tile)
    for a,e in narrows():
        if not tile and (a[1]>H_-115 or np.hypot(a[0]-(W-96),a[1]-(H_-100))<95): continue
        t=1. if tile else pop(i,24+a[0]/W*16+a[1]/H_*8,8); q=a+(e-a)*max(t,.05)
        if np.linalg.norm(e-a)<14: o.disc(a,4.2,WHT,t*.95,ring=(20,22,30),rw=1.6); continue
        o.arrow(a,q,WHT,4.2,t,head=15,halo=1.6)
    if tile: return o.over(b)
    edge(o,x); t=pop(i,30); r=62; cx,cy=W-34-r,H_-46-r+8; yy,xx=np.mgrid[-r:r,-r:r]+.5; q=np.hypot(xx,yy)/r; z=np.sqrt(np.clip(1-q*q,0,1)); s=np.stack([xx/r,-yy/r,z],-1)*.5+.5; m=np.clip((1-q)*r+.5,0,1)*t; y0,x0=cy-r,cx-r; b[y0:y0+2*r,x0:x0+2*r]=b[y0:y0+2*r,x0:x0+2*r]*(1-m[...,None])+s*m[...,None]
    name(o,'Surface normals',i,tile); return o.over(b)
# ---------------------------------------------------------------- 5 detection, 6 segmentation
def bbox(m): ys,xs=np.where(m>.5); return xs.min(),ys.min(),xs.max()+1,ys.max()+1
DET=[('cooker','pressure cooker'),('saucepan','saucepan'),('pan','frying pan'),('eggs','eggs'),('sauce','bottle'),('olive','olive oil'),('redjar','jar'),('teal','spice jar')]
def s_detection(i,tile=False):
    k=1.9 if tile else 1.; f=film(F0); b,x=(f,9e9) if tile else wipe(nrmimg(),f,i,0,18); o=Ov(W,H_,k); b=shade(b*.93,tile)
    for j,(n,t) in enumerate(DET):
        a=1. if tile else pop(i,16+4*j,8); 
        if a<=0: continue
        m=vis(n) if n!='pan' else np.maximum(vis('pan'),vis('eggs')); x0,y0,x1,y1=bbox(m); c=H(COL[n]); x0,y0,x1,y1=max(x0,4),max(y0,4),min(x1,W-4),min(y1,H_-4); g=(1-a)*18; q=[(x0-g,y0-g),(x1+g,y0-g),(x1+g,y1+g),(x0-g,y1+g)]; o.line(q,c,4.6,a,close=True,halo=1.4)
    if not tile:
        at=dict(cooker=(1,'t'),saucepan=(1,'b'),pan=(1,'b'),eggs=(1,'b'),sauce=(1,'t'),olive=(0,'b'),redjar=(1,'b'),teal=(1,'b'))
        for j,(n,t) in enumerate(DET):
            a=pop(i,19+4*j,8); m=vis(n) if n!='pan' else np.maximum(vis('pan'),vis('eggs')); x0,y0,x1,y1=bbox(m); x0,x1=max(x0,4),min(x1,W-4); l,v=at[n]; o.chip((x0-2 if l else x1+2,y0-1 if v=='t' else y1+1),t,H(COL[n]),px=33,anchor=('l' if l else 'r')+('b' if v=='t' else 't'),a=a,pad=(11,7),r=7,fill=tuple(int(v_*.34) for v_ in H(COL[n])),fa=.95)
        edge(o,x)
    name(o,'Object detection',i,tile); return o.over(b)
SEGO=['cooker','saucepan','pan','eggs','sauce','olive','redjar','soy','bbq','teal','mill','oil','gold','pepper','griddle','grate','burner','knob','plug']
@functools.lru_cache(None)
def cont(n,am=False): m=amo(n) if am else vis(n); return contours(m,amin=60)
def segfill(b,names,al,t=.62):
    l=(b@np.array([.299,.587,.114],np.float32))[...,None]
    for n in names:
        a=al(n)
        if a<=0: continue
        c=np.array(H(COL[n]),np.float32)/255; m=vis(n)[...,None]*a; fill=np.clip(c*((.44 if n!='eggs' else .62)+.80*l)+.10*l,0,1); b=b*(1-m*t)+fill*m*t
    return b
def s_segmentation(i,tile=False):
    k=1.6 if tile else 1.; f=film(F0); g=gray(f,.25,.62); u=1. if tile else ease(i/14); b=f*(1-u)+g*u; al=lambda n:1. if tile else pop(i,8+2.2*SEGO.index(n),9); b=segfill(b*1.,SEGO,al,.80); o=Ov(W,H_,k); b=shade(b,tile)
    for n in SEGO:
        for c in cont(n): o.line(c,tuple(int(255-(255-v)*.55) for v in H(COL[n])),2.6,al(n),close=True,caps=False)
    name(o,'Segmentation',i,tile); return o.over(b)
# ---------------------------------------------------------------- 7 amodal
def hatch(m,col,phase=0.,st=15,wd=5.5):
    yy,xx=np.mgrid[:H_,:W]; d=((xx+yy)*.7071+phase)%st; a=np.clip(np.minimum(d,st-d)-(st-wd)/2+.5,0,1)*m; return a[...,None],np.array(col,np.float32)/255
@functools.lru_cache(1)
def burner_r():
    m=amo('burner'); n,l,st,ce=cv2.connectedComponentsWithStats((m>.5).astype(np.uint8)); p=P(np.array([[505,-563.5,18]]))[0]; k=min(range(1,n),key=lambda j:np.hypot(*(ce[j]-p))+(st[j][4]<2500)*1e4); return m*(l==k)
@functools.lru_cache(1)
def AMO():
    F=np.clip(vis('pan')+vis('eggs')+vis('saucepan'),0,1); out={}
    for n in ('redjar','bbq','teal','soy','cooker'): a=amo(n); h=np.clip(a-vis(n),0,1)*F; out[n]=(a,h,float((h>.5).sum()/(a>.5).sum()))
    a=burner_r(); h=np.clip(a-vis('burner'),0,1); out['burner']=(a,h,float((h>.5).sum()/(a>.5).sum())); return out
def s_amodal(i,tile=False):
    k=1.7 if tile else 1.; f=film(F0); R_=still('nopans_3800'); u=1. if tile else ease((i-6)/22); A=AMO(); b=f*(1-u)+R_*u; o=Ov(W,H_,k)
    ghost=np.clip(vis('pan')+vis('eggs')+vis('saucepan'),0,1); b=b*(1-u*.10*ghost[...,None])+f*(u*.10*ghost[...,None])
    ta=1. if tile else pop(i,24,14)
    for n in ('burner','soy','redjar','bbq','teal'):
        a,h,q=A[n]; c=H(COL[n]); hm,cc=hatch(h,c); b=b*(1-.20*ta*h[...,None])+cc*.20*ta*h[...,None]; b=b*(1-.62*ta*hm)+cc*.62*ta*hm
    b=shade(b,tile)
    for n in ('saucepan','pan'):
        for c in contours(np.maximum(vis('pan'),vis('eggs')) if n=='pan' else vis(n),amin=3000): o.line(c,WHT,3.2,.85*u,dash=(11,9),close=True,caps=False,halo=1.)
    for n in ('burner','soy','redjar','bbq','teal'):
        for c in contours(A[n][0],amin=400): o.line(c,H(COL[n]),4,ta,close=True,caps=False,halo=1.2)
    if not tile:
        for j,(n,t,(x,y),an) in enumerate((('redjar','jar',(24,664),'lm'),('teal','spice jar',(W-24,664),'rm'),('burner','burner',(330,1196),'mm'))):
            q=int(round(100*A[n][2])); a=pop(i,36+7*j); m=A[n][0]; ys,xs=np.where(m>.5); c=H(COL[n])
            if n=='redjar': o.line([(xs.mean(),ys.max()+2),(xs.mean(),y-22)],c,3,a,halo=1.2)
            if n=='teal': o.line([(xs.max()+1,ys.max()-20),(xs.max()+34,y-22)],c,3,a,halo=1.2)
            if n=='burner': o.line([(xs.mean(),ys.max()+2),(xs.mean(),y-22)],c,3,a,halo=1.2); x=xs.mean()
            o.chip((x,y),f'{t} {q}% hidden',c,px=36,anchor=an,a=a)
    name(o,'Amodal completion',i,tile); return o.over(b)
# ---------------------------------------------------------------- 8 counting
CF=1080; CN=[('soy',95),('redjar',44),('bbq',60),('teal',55),('oil',150),('mill',75),('sauce',120),('gold',150),('pepper',60),('olive',100),('green',120),('salt',70)]
def cxy(n): return defs.SAUCE['xy'] if n=='sauce' else defs.OLIVE['xy'] if n=='olive' else defs.OBJ[n]['xy']
def ccrop(tile=False):
    z=1.2; x0,y0=178,315; M=np.float32([[z*K,0,-x0*z*K],[0,z*K,-y0*z*K]]); return M
def s_counting(i,tile=False):
    k=1.7 if tile else 1.; M=ccrop(); g=pp.film(CF); b=np.clip(cv2.warpAffine(g,M,(W,H_),flags=cv2.INTER_CUBIC),0,1); u=1. if tile else ease(i/8); b=b if tile else film(F0)*(1-u)+b*u; b=shade(b,tile); o=Ov(W,H_,k); cnt=0
    for j,(n,z) in enumerate(CN):
        x,y=cxy(n); p=pp.proj(CF,np.array([[x,y,z]],float)/1000)[0][0]+((-19,-14) if n=='pepper' else (0,0)); q=M[:,:2]@p+M[:,2]; a=1. if tile else pop(i,10+4*j,6); cnt+=a>.5; r=25*(1+.25*(1-a)); o.disc(q,r if not tile else 21,H('#0E1218') if not tile else AMB,a*.92 if not tile else 1.,ring=AMB if not tile else H('#0E1218'),rw=3.4 if not tile else 1.6)
        o.text((q[0],q[1]+1),str(j+1),32 if not tile else 29,WHT if not tile else H('#0E1218'),680 if not tile else 800,'mm',a)
    if not tile: o.chip((W-24,96),f'{max(cnt,1)} '+('bottles and jars' if cnt>1 else 'bottle'),AMB,anchor='rm',a=pop(i,11))
    name(o,'Counting',i,tile); return o.over(b)
# ---------------------------------------------------------------- 9 metric size
def rotz(a): a=np.radians(a); return np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
def dim(o,A,B,tick,col,t,w=4.4,halo=1.6):
    """dimension line between two 3D points (mm) with end ticks along tick (mm)"""
    A,B,tick=map(lambda v:np.asarray(v,float),(A,B,tick)); m=(A+B)/2; a,b=P([m+(A-m)*t])[0],P([m+(B-m)*t])[0]; o.line([a,b],col,w,1.,halo=halo)
    for X,s in ((A,1),(B,1)): Y=m+(X-m)*t; o.line(P([Y-tick,Y+tick]),col,w,1.,halo=halo)
    return a,b
def ring3(c,r,z,n=160): a=np.linspace(0,2*np.pi,n,endpoint=False); return np.c_[c[0]+r*np.cos(a),c[1]+r*np.sin(a),np.full(n,z)]
def widest(c,r,z):
    """diameter of a horizontal circle that is widest in the picture"""
    a=np.linspace(0,np.pi,361); e=np.c_[np.cos(a),np.sin(a),0*a]*r; c=np.array([*c,z]); L=np.linalg.norm(P(c+e)-P(c-e),axis=1); j=int(np.argmax(L)); return c-e[j],c+e[j],e[j]/r
def s_metric(i,tile=False):
    k=2. if tile else 1.; f=film(F0); u=1. if tile else ease(i/10); b=f*(1-.24*u); o=Ov(W,H_,k); b=shade(b,tile); t=[1.]*4 if tile else [pop(i,8+9*j,12) for j in range(4)]
    pc=defs.PAN['xy']; co=defs.COOK['xy']; OL=defs.OLIVE; SA=defs.SAUCE; R_,_,C=pp.cam(F0); rt=R_[0]*1.; rt[2]=0; rt/=np.linalg.norm(rt)
    if t[0]>0:
        o.line(P(ring3(pc,162.9,108)),AMB,3.6,t[0],close=True,halo=1.2); A,B,e=widest(pc,162.9,108); a,b_=dim(o,A,B,np.cross(e,[0,0,1])*13,AMB,t[0]); m1=(a+b_)/2
    if t[1]>0:
        o.line(P(ring3(co,118,204)),CY,3.6,t[1],close=True,halo=1.2); A,B,e=widest(co,118,253); a,b_=dim(o,A,B,[0,0,9],CY,t[1]); m2=a*.62+b_*.38
    def height(c,h,off,col,tt): X=np.array([c[0],c[1],0])+rt*off; return dim(o,X,X+[0,0,h],rt*8,col,tt)
    if t[2]>0: a3,b3=height(SA['xy'],261.4,-58,H('#D8A6FF'),t[2])
    if t[3]>0: a4,b4=height(OL['xy'],221,-50,H('#7BE88E'),t[3])
    if not tile:
        o.chip((m1[0],m1[1]-2),'Ø 326 mm',AMB,px=42,a=pop(i,14)) if t[0]>0 else 0
        o.chip((m2[0]-6,m2[1]-36),'Ø 236 mm',CY,px=36,a=pop(i,23)) if t[1]>0 else 0
        o.chip((b3[0]-6,b3[1]-34),'261 mm',H('#D8A6FF'),px=36,a=pop(i,32)) if t[2]>0 else 0
        o.chip((min(b4[0]+30,W-80),b4[1]-34),'221 mm',H('#7BE88E'),px=36,a=pop(i,41)) if t[3]>0 else 0
    name(o,'Metric size',i,tile); return o.over(b)
# ---------------------------------------------------------------- 10 6-DoF pose
BOX=[('cooker',defs.COOK['xy'],7,(240,240,303),0),('saucepan',defs.SAUCEPAN['xy'],43,(217,217,128),18),('pan',defs.PAN['xy'],-10,(326,326,92),18),('sauce',defs.SAUCE['xy'],-5,(74,74,261),0),('olive',defs.OLIVE['xy'],29,(66,62,221),0),('teal',defs.OBJ['teal']['xy'],0,(44,44,110),0),('redjar',defs.OBJ['redjar']['xy'],0,(79,79,87),0)]
def vline(o,A,B,col,w,a,d=None,n=60,eps=.012):
    """3D segment (mm): solid where visible, faint and dashed where the depth map is in front of it"""
    X=np.linspace(A,B,n); p,z=pp.proj(F0,X/1000); d=DEP(); u,v=np.round(p[:,0]).astype(int),np.round(p[:,1]).astype(int); ins=(u>=0)&(u<1080)&(v>=0)&(v<1920); q=np.full(n,9.); q[ins]=np.nan_to_num(d[v[ins],u[ins]],nan=9.); V=z<=q+eps; p=p*K; s=0
    for e in range(1,n+1):
        if e==n or V[e]!=V[s]:
            seg=p[s:min(e+1,n)]
            if len(seg)>1: o.line(seg,col,w if V[s] else w*.8,a if V[s] else a*.55,dash=None if V[s] else (7,8),halo=1.3 if V[s] else 0,caps=bool(V[s]))
            s=e
def s_pose6d(i,tile=False):
    k=1.9 if tile else 1.; f=film(F0); u=1. if tile else ease(i/10); b=f*(1-.30*u); b=shade(b,tile); o=Ov(W,H_,k); ax={}
    for j,(n,c,yaw,(dx,dy,dz),z0) in enumerate(BOX):
        a=1. if tile else pop(i,5+4*j,10)
        if a<=0: continue
        R=rotz(yaw); cc=np.array([c[0],c[1],z0]); V=[cc+R@np.array([sx*dx/2,sy*dy/2,h*dz*a]) for h in (0,1) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]; col=H(COL[n])
        for p,q in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]: vline(o,V[p],V[q],col,3.8,a)
        L=95 if n in('pan','cooker','saucepan') else 58; O=cc+[0,0,8 if n=='pan' else dz]; g=P([O]+[O+R@np.array(e)*L*a for e in np.eye(3)]); ax[n]=g
    for j,(n,*_) in enumerate(BOX):
        if n in ax:
            a=1. if tile else pop(i,9+4*j,10); g=ax[n]
            for q,cc in ((3,'#4F8DFF'),(2,'#3DDC84'),(1,'#FF4D4D')): o.arrow(g[0],g[0]+(g[q]-g[0])*a,H(cc),5.4,a,head=17,halo=1.5)
    if not tile:
        a=pop(i,36); x,y=defs.PAN['xy']; o.chip((388,1000),'x 505   y −564   z 18 mm',H(COL['pan']),px=36,a=a); o.chip((388,1060),'yaw −10°   pitch 0°   roll 0°',H(COL['pan']),px=36,a=pop(i,40)); a=pop(i,44); o.chip((W-16,640),'yaw 29°',H(COL['olive']),px=36,anchor='rm',a=a); o.chip((16,770),'yaw 43°',H(COL['saucepan']),px=36,anchor='lm',a=pop(i,48))
    name(o,'6-DoF object pose',i,tile); return o.over(b)
# ---------------------------------------------------------------- 11 materials
@functools.lru_cache(1)
def MATS():
    v=lambda *n:np.clip(sum(vis(q) for q in n),0,1); m=lambda *n:mvis(*n); lab=m('l_bbq','l_mill','l_oil','l_olive','l_pep','l_red','l_s0','l_s3','l_soy','l_teal','labback','goldlab','goldlab2','olgreen','whiteprint','capblack','capred','oilcap','goldcap','redcap','redlid','saucecap','saucegold','tealcap','capwhite','creamcoat','creamin','quartz','iron')
    gl=np.clip(v('sauce','oil','gold','olive','mill','soy')-lab,0,1); w=np.clip(m('beechpan','beechsaucepan','beechknob'),0,1); ce=np.clip(m('creamcoat','creamin')*v('pan','saucepan')-w,0,1); st=np.clip(m('cooksteel','panelsteel','alu','knobside','knobtop','knobtop.001','knobtop.002','knobtop.003','knobtop.004'),0,1); ir=np.clip(m('griddle','griddleside','iron')*v('griddle','grate'),0,1); qz=m('quartz')*v('counter')
    return dict(steel=st,ceramic=ce,wood=w,glass=gl,iron=ir,quartz=qz)
MC=[('steel','brushed steel','ball_cooksteel','#8CC8FF',(20,392),'lm'),('glass','glass','ball_olglass','#7BE88E',(W-20,300),'rm'),('wood','wood','ball_beechpan','#FFB066',(W-20,1010),'rm'),('ceramic','ceramic coating','ball_creamcoat','#FFE9A8',(388,672),'mm'),('quartz','quartz','ball_quartz','#D8B4FE',(W-20,618),'rm'),('iron','cast iron','ball_iron','#FF9C8F',(20,1010),'lm')]
@functools.lru_cache(None)
def ball(n,d):
    import grade as G; a=cv2.imread(f'pas/{n}.exr',cv2.IMREAD_UNCHANGED).astype(np.float32); m=np.clip(a[...,3],0,1); rgb=G.comp(f'pas/{n}.exr').astype(np.float32); yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]; c=(a.shape[0]-1)/2; r=c/1.06; m=np.clip(r-np.hypot(xx-c,yy-c)+.5,0,1); im=cv2.resize(np.dstack([rgb,m]),(d,d),interpolation=cv2.INTER_AREA); return im
def s_materials(i,tile=False):
    k=1.7 if tile else 1.; f=film(F0); u=1. if tile else ease(i/10); g=gray(f,.82,.58); e_=vis('eggs')[...,None]; g=g*(1-e_)+f*.94*e_; b=f*(1-u)+g*u; M=MATS(); o=Ov(W,H_,k); tt={}
    for j,(n,*_) in enumerate(MC):
        a=1. if tile else pop(i,7+7*j,9); tt[n]=a; c=np.array(H(_[2]),np.float32)/255; m=M[n][...,None]*a; l=(f@np.array([.299,.587,.114],np.float32))[...,None]; b=b*(1-m)+m*np.clip(f*(.52+.48*1)*(1-.34)+.34*c*(.35+.9*l),0,1)
    b=shade(b,tile)
    for j,(n,t,bn,c,xy,an) in enumerate(MC):
        for q in contours(M[n],amin=350): o.line(q,H(c),2.8,tt[n],close=True,caps=False)
    b=o.over(b)
    if not tile:
        o=Ov(W,H_,k); put=[]
        for j,(n,t,bn,c,xy,an) in enumerate(MC):
            a=pop(i,11+7*j,9)
            if a<=0: continue
            d=78; tw=o.tw(t,37); w=tw+d+36; x0=xy[0]-(0 if an[0]=='l' else w/2 if an[0]=='m' else w); y=xy[1]; B=(x0,y-d/2-6,x0+w,y+d/2+6)
            o._do([(B[0],B[1]),(B[2],B[3])],3,a,lambda dr,ox,oy,L:dr.rounded_rectangle((B[0]*S-ox,B[1]*S-oy,B[2]*S-ox,B[3]*S-oy),45*S,fill=(13,16,21,222),outline=(*H(c),255),width=int(2.6*S))); o.text((x0+d+18,y+1),t,37,WHT,560,'lm',a); put.append((bn,d,int(x0+7),int(y-d/2),a))
        b=o.over(b)
        for bn,d,x,y,a in put: q=ball(bn,d); m=q[...,3:]*a; b[y:y+d,x:x+d]=b[y:y+d,x:x+d]*(1-m)+q[...,:3]*m
    o=Ov(W,H_,k); name(o,'Materials',i,tile); return o.over(b)
# ---------------------------------------------------------------- 12 contact
@functools.lru_cache(1)
def CONTACT():
    """contact patches in mm: (group, polygon, z)"""
    from shapely.geometry import Point,box as Bx; from shapely.affinity import rotate,translate
    X=[118,178,237,296,355,413,474,535]; hw=3.4; bars=[Bx(x-hw,-551+3,x+hw,-461) if x not in(237,474) else Bx(x-hw,-718,x+hw,-461) for x in X]+[Bx(x-hw,-718,x+hw,-628-3) for x in X if x not in(237,474)]+[Bx(x-79+4,-588.5-hw,x+79-4,-588.5+hw) for x in(237,474)]
    out=[]; from shapely.ops import unary_union
    for g,c,r in (('pan',defs.PAN['xy'],106),('saucepan',defs.SAUCEPAN['xy'],86)):
        D=Point(c).buffer(r,64)
        for q in bars:
            z=D.intersection(q)
            if z.area>12: out.append((g,z,18))
    ring=lambda c,r,w:Point(c).buffer(r,64).difference(Point(c).buffer(r-w,64)); out.append(('cooker',ring(defs.COOK['xy'],107,11),0))
    for n,v in defs.OBJ.items():
        r=[p[0] for p in v['prof'] if p[0]>0][0]; out.append((n,ring(v['xy'],r+1.2,max(4.5,r*.22)),0))
    for n,(w,d,yaw) in dict(sauce=(66,66,-5),olive=(58,54,29)).items(): c=defs.SAUCE['xy'] if n=='sauce' else defs.OLIVE['xy']; q=rotate(Bx(-w/2+7,-d/2+7,w/2-7,d/2-7).buffer(7,16),yaw,origin=(0,0)); q=q.difference(q.buffer(-7)); out.append((n,translate(q,*c),0))
    return out
def pmask(poly,z,ss=2):
    m=np.zeros((H_*ss,W*ss),np.uint8); q=P(np.c_[np.array(poly.exterior.coords),np.full(len(poly.exterior.coords),z)])*ss; cv2.fillPoly(m,[np.int32(q*16)],255,cv2.LINE_AA,4)
    for h in poly.interiors: q=P(np.c_[np.array(h.coords),np.full(len(h.coords),z)])*ss; cv2.fillPoly(m,[np.int32(q*16)],0,cv2.LINE_AA,4)
    return cv2.resize(m,(W,H_),interpolation=cv2.INTER_AREA).astype(np.float32)/255
@functools.lru_cache(1)
def cmasks(): return [(g,pmask(q,z),q.area) for g,q,z in CONTACT()]
OBJS=['cooker','saucepan','sauce','olive','redjar','soy','bbq','teal','mill','oil','gold','pepper']
def s_contact(i,tile=False):
    k=1.7 if tile else 1.; f=film(F0); R_=still('under_3800'); u=1. if tile else ease((i-4)/20); ob=np.clip(sum(vis(n) for n in OBJS+['pan','eggs','green','salt']),0,1)[...,None]; dk=R_*.62; b=f*(1-u)+(dk*(1-.16*ob)+f*.16*ob)*u; b=shade(b,tile); order={'pan':0,'saucepan':1,'cooker':2}; n1=0
    fil=np.zeros((H_,W,3),np.float32); al=np.zeros((H_,W),np.float32); seen=0
    for j,(g,m,ar) in enumerate(cmasks()):
        t0=22+(order[g]*5+(j%9)*1.0 if g in order else 34+(j%12)*1.); a=1. if tile else pop(i,t0,8); c=np.array(H('#FFB23E') if g in('pan','saucepan') else H('#4FE3F7'),np.float32)/255; fil+=c*(m*a)[...,None]; al=np.maximum(al,m*a); seen+=a>.5
    gl=sum(cv2.GaussianBlur(fil,(0,0),s_)*w for s_,w in ((5,.75),(16,.65),(42,.45))); b=np.clip(b*(1-al[...,None]*.92)+fil*.98+gl*.9+al[...,None]*.12,0,1); o=Ov(W,H_,k)
    for n in OBJS+['pan']:
        for c in contours(np.maximum(vis('pan'),vis('eggs')) if n=='pan' else vis(n),amin=500): o.line(c,WHT,2.4,.60*u,close=True,caps=False)
    if not tile:
        C=CONTACT(); np_,ns=sum(g=='pan' for g,*_ in C),sum(g=='saucepan' for g,*_ in C); o.chip((388,1180),f'frying pan on {np_} grate bars',H('#FFB23E'),px=36,a=pop(i,34)); o.chip((W-24,96),f'{sum(g not in ("pan","saucepan") for g,*_ in C)} objects on the counter',H('#4FE3F7'),px=36,anchor='rm',a=pop(i,42))
    name(o,'Contact and support',i,tile); return o.over(b)
# ---------------------------------------------------------------- 13 optical flow, 14 tracking
@functools.lru_cache(64)
def sam(f,p):
    z=np.load(f'mtrk/{f:05d}.npz'); 
    if 'm:'+p not in z: return np.zeros((1920,1080),np.float32)
    h,w=z['shape']; m=np.unpackbits(z['m:'+p],axis=1)[:,:h*w].reshape(-1,h,w); s=z['s:'+p]
    if p=='spatula': b=z['b:'+p]; k=int(np.argmax((b[:,3]-b[:,1])*(s>.3))); return m[k].astype(np.float32)
    return m[s>.45].any(0).astype(np.float32) if (s>.45).any() else m[0].astype(np.float32)
@functools.lru_cache(1)
def wheel():
    """hue by direction, readable on dark film"""
    import colorsys; return np.array([colorsys.hsv_to_rgb(h/360,.78,1.) for h in range(360)],np.float32)
def flowcol(u,v,mx): m=np.hypot(u,v); a=(np.degrees(np.arctan2(v,u))%360).astype(int)%360; c=wheel()[a]; q=np.clip(m/mx,0,1)[...,None]; return c,q
FF=lambda i:4942+int(round(i*60/(N-1)))
@functools.lru_cache(4)
def flow(f,d=2):
    g=lambda k:cv2.resize(cv2.cvtColor(cv2.imread(f'full/{k:05d}.jpg'),cv2.COLOR_BGR2GRAY),(W,H_),interpolation=cv2.INTER_AREA); D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); D.setFinestScale(1); a=D.calc(g(f),g(f+d),None); b=D.calc(g(f),g(f-d),None); fl=(a-b)/2/d
    m=np.clip(rs(np.maximum(np.maximum(sam(f,'spatula'),sam(f,'hand')),sam(f,'arm'))),0,1); w=(m>.5).astype(np.float32); med=np.dstack([cv2.medianBlur(fl[...,k].astype(np.float32),5) for k in (0,1)]); sm=cv2.GaussianBlur(med*w[...,None],(0,0),11)/np.maximum(cv2.GaussianBlur(w,(0,0),11),1e-3)[...,None]; return sm,cv2.GaussianBlur(w,(0,0),1.0),med
def s_flow(i,tile=False):
    k=1.8 if tile else 1.; f=FF(i); im=film(f); fl,m,raw=flow(f); u=1. if tile else ease(i/8); g=gray(im,.18,.50); mx=9.; c,q=flowcol(fl[...,0],fl[...,1],mx); l=(im@np.array([.299,.587,.114],np.float32))[...,None]; a=(m[...,None]*.95*np.clip(q*3.2-.10,0,1))*u; b=(im*(1-u)+g*u); b=b*(1-a)+np.clip(c*(.35+.95*l),0,1)*a; b=shade(b,tile); o=Ov(W,H_,k); st=54 if not tile else 70
    for y in range(40,H_-(130 if not tile else 0),st):
        for x in range(30,W,st):
            if m[y,x]<.9: continue
            v=fl[y,x]; n=np.hypot(*v)
            if n<.8: o.disc((x,y),3,WHT,.8*u); continue
            o.arrow((x,y),np.array([x,y])+v*7.5,WHT,3.8,u,head=14,halo=1.5)
    if not tile:
        r=60; cx,cy=W-34-r,H_-46-r+8; yy,xx=np.mgrid[-r:r,-r:r]+.5; cc,_=flowcol(xx,yy,1.); d=np.hypot(xx,yy)/r; sat=np.clip(d,0,1)[...,None]; w_=cc*sat+(1-sat)*1.; mm=(np.clip((1-d)*r+.5,0,1)*u)[...,None]; b[cy-r:cy+r,cx-r:cx+r]=b[cy-r:cy+r,cx-r:cx+r]*(1-mm)+w_*mm
    name(o,'Optical flow',i,tile); return o.over(b)
TF=lambda i:4050+2*int(round(i*61/(N-1)))
@functools.lru_cache(1)
def SPH():
    pos,ok=POS(); c,T=PART(); m=c[::2,::2]==T['saucepan']; return pos[m]
@functools.lru_cache(64)
def turner(f):
    """turner mask without the saucepan handle that SAM sometimes joins to it"""
    m=sam(f,'spatula')>.5; p,z=pp.proj(f,SPH()); h=np.zeros(m.shape,np.uint8); u,v=np.round(p[:,0]).astype(int),np.round(p[:,1]).astype(int); k=(u>=0)&(u<1080)&(v>=0)&(v<1920); h[v[k],u[k]]=1; h=cv2.dilate(h,np.ones((25,25),np.uint8))>0; a=m&~h; b=m&h
    if b.sum()<200 or a.sum()<500: return m.astype(np.float32)
    ys,xs=np.where(a); n,l,st,ce=cv2.connectedComponentsWithStats(a.astype(np.uint8)); big=1+int(np.argmax(st[1:,4])); yb,xb=np.where(l==big); top=np.argsort(yb)[:400]; x0,y0=xb[top].mean(),yb[top].mean(); up=ys<b.nonzero()[0].min()+20
    x1,y1=(xs[up].mean(),ys[up].mean()) if up.sum()>200 else (x0+(x0-xb.mean())*.6,y0-300); yy,xx=np.where(b); t=(yy-y0)/(y1-y0+1e-6); d=np.abs(xx-(x0+(x1-x0)*t)); keep=d<30; a[yy[keep],xx[keep]]=True; n,l,st,ce=cv2.connectedComponentsWithStats(a.astype(np.uint8)); return (a&np.isin(l,[q for q in range(1,n) if st[q,4]>900])).astype(np.float32)
@functools.lru_cache(64)
def armhand(f): return cv2.morphologyEx(np.maximum(sam(f,'hand'),sam(f,'arm')),cv2.MORPH_CLOSE,np.ones((31,31),np.uint8))
def trkm(f,p): return turner(f) if p=='spatula' else armhand(f)
@functools.lru_cache(1)
def TRK():
    """blade tip of the turner and wrist side of the hand, from the masks, smoothed over time"""
    fs=list(range(4050,4173,2)); A=[]
    for f in fs:
        q=[]
        for p in ('spatula','hand'):
            m=rs(trkm(f,p))>.5; n,l,st,ce=cv2.connectedComponentsWithStats(m.astype(np.uint8)); 
            if n<2: q.append((np.nan,)*6); continue
            j=1+int(np.argmax(st[1:,4])); m=l==j; ys,xs=np.where(m)
            if p=='spatula': y1=np.percentile(ys,99.6); s_=ys>y1-70; tip=(xs[s_].mean(),ys[s_].mean())
            else: y1=np.percentile(ys,99.6); s_=ys>y1-265; tip=(xs[s_].mean(),ys[s_].mean()); m=m&(np.arange(H_)[:,None]>y1-300); ys,xs=np.where(m)
            q.append((*tip,xs.min(),ys.min(),xs.max(),ys.max()))
        A.append(q)
    A=np.array(A,float); from scipy.ndimage import gaussian_filter1d
    for a in range(2):
        for c in range(6): v=A[:,a,c]; ok=np.isfinite(v); v=np.interp(np.arange(len(v)),np.where(ok)[0],v[ok]); A[:,a,c]=gaussian_filter1d(v,2.6 if c<2 else 1.3)
    return fs,A
def s_tracking(i,tile=False):
    k=1.9 if tile else 1.; f=TF(i); fs,A=TRK(); j=fs.index(f); im=film(f); u=1. if tile else ease(i/8); b=im*(1-.36*u); o=Ov(W,H_,k); cs=[H('#FFB23E'),H('#4FE3F7')]
    for p,c in (('spatula',cs[0]),('hand',cs[1])):
        m=rs(trkm(f,p)); a_=(.40 if p=='spatula' else .16)*u; b=b*(1-m[...,None]*a_)+(im*.45+np.array(c,np.float32)/255*.55)*m[...,None]*a_
    b=shade(b,tile); now=rs(np.maximum(turner(f),armhand(f)))
    for e in range(max(0,j-52),j-4,13):
        m=np.clip(rs(turner(fs[e]))-now,0,1)[...,None]*(.12+.26*(e-max(0,j-52))/52)*u; b=b*(1-m)+np.array(cs[0],np.float32)/255*m
    for p,a,c in (('spatula',0,cs[0]),('hand',1,cs[1])):
        for q in contours(rs(trkm(f,p)),amin=900): o.line(q,c,3.4,u,close=True,caps=False,halo=1.2)
        T=A[:j+1,a,:2]; e0=max(0,j-70)
        if j>e0: o.line(T[e0:j+1],(8,10,14),7.6,.5*u)
        for e in range(e0,j,5): g=min(e+5,j); o.line(T[e:g+1],c,5.2,(.35+.65*(e-e0)/max(1,j-e0))*u,caps=False)
        o.disc(T[-1],9,WHT,u,ring=c,rw=5)
        if not tile:
            x0,y0,x1,y1=A[j,a,2:]
            if a: w=o.tw('hand',36)+32; o.chip((min(W-w-14,x1+14),y0+34),'hand',c,px=36,anchor='lm',a=u)
            else: w=o.tw('turner',36)+32; o.chip((max(w+14,x0-12),y1-60),'turner',c,px=36,anchor='rm',a=u)
    name(o,'Object tracking',i,tile); return o.over(b)
# ---------------------------------------------------------------- 15 state over time
@functools.lru_cache(None)
def camf(f):
    J=PATH()[0]; 
    if f in J: return pp.cam(f)
    a=int(J[J<f].max()); b=int(J[J>f].min()); w=(f-a)/(b-a); from scipy.spatial.transform import Rotation as Ro,Slerp; A,B=pp.cam(a),pp.cam(b); R=Slerp([0,1],Ro.from_matrix([A[0],B[0]]))(w).as_matrix(); C=A[2]*(1-w)+B[2]*w; return R,-R@C,C
def pj(c,X): Y=X@c[0].T+c[1]; return np.c_[Y[:,0]/Y[:,2]*1620+540,Y[:,1]/Y[:,2]*1620+960]
def rect(f,y0,h,z=.026,dx=0,zoom=1.):
    p=[] ; c0=np.array([.5053,-.5635,z]); X=np.array([c0+[.1*np.cos(a),.1*np.sin(a),0] for a in np.radians([0,90,180,270])]); src=pj(camf(f),X); dst=(pj(pp.cam(F0),X)-[540+dx,y0+h/2])*K*zoom+[W/2,h*K/2]; M=cv2.getPerspectiveTransform(np.float32(src),np.float32(dst*2)); q=f'st/{f:05d}.jpg'; q=q if os.path.exists(q) else f'full/{f:05d}.jpg'; im=cv2.imread(q)[...,::-1].astype(np.float32)/255; hh=int(round(h*K)); r=cv2.warpPerspective(im,M,(W*2,hh*2),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); return np.clip(cv2.resize(r,(W,hh),interpolation=cv2.INTER_AREA),0,1)
ST=[(490,'empty','#93A4BD'),(683,'pouring','#7DD3FC'),(1040,'liquid','#FFE14D'),(5098,'set','#FFB23E')]
def s_state(i,tile=False):
    k=1.; b=np.full((H_,W,3),np.array([14,15,17],np.float32)/255,np.float32); o=Ov(W,H_,k); h=326; g=6; f0=film(F0)
    if tile: return None
    for j,(a,t,c) in enumerate(ST):
        y=j*(h+g); u=pop(i,-3+8*j,9); fr=a+(i if t!='liquid' else int(i*.5)); r=rect(fr,925,h/K); b[y:y+h]=b[y:y+h]*(1-u)+r*u; sec=int(fr/30); x=30
        o.chip((22,y+22),f'{sec} s',None,px=36,anchor='lt',a=u); w=o.tw(f'{sec} s',36)+30; o.chip((22+w+10,y+22),t,H(c),px=36,anchor='lt',a=u)
    u=1-ease(i/6); b=b*(1-u)+f0*u; name(o,'State over time',i,tile); return o.over(b)
# ---------------------------------------------------------------- 16 novel views
@functools.lru_cache(1)
def NVA():
    c=np.array([.45,-.52,.06]); C=PATH()[1]-c; C/=np.linalg.norm(C,axis=1)[:,None]; out=[]
    for S_ in SH('C'): v=np.array(S_[1])-c; v/=np.linalg.norm(v); out.append(float(np.degrees(np.arccos(np.clip((C@v).max(),-1,1)))))
    return out
def s_novel(i,tile=False):
    b=shot('C',i); u=1-ease((i-1)/9)
    if u>0 and not tile: b=b*(1-u)+film(F0)*u
    b=shade(b,tile); o=Ov(W,H_)
    if not tile: a=pop(i,14); o.chip((W-24,96),'rendered view',AMB,anchor='rm',a=a); o.chip((W-24,158),f'{NVA()[i]:.0f}° from the nearest camera',None,px=36,anchor='rm',a=a)
    name(o,'Novel views',i,tile); return o.over(b)
SEG=['input','intrinsics','pose','depth','normals','detection','segmentation','amodal','counting','metric','pose6d','materials','contact','flow','tracking','state','novel']

def tile(n):
    """still for the page list, 480x320"""
    w,h=480,320
    if n=='materials':
        b=np.full((h,w,3),np.array([20,22,27],np.float32)/255,np.float32)
        for j,(_,_,bn,c,*r) in enumerate(MC): d=136; x=int(w*(j%3+.5)/3-d/2+(1-(j%3))*8); y=int(h*(j//3+.5)/2-d/2+(3 if j<3 else -3)); q=ball(bn,d); b[y:y+d,x:x+d]=b[y:y+d,x:x+d]*(1-q[...,3:])+q[...,:3]*q[...,3:]
        return b
    if n=='state':
        b=np.zeros((h,w,3),np.float32); fr=(515,712,5140); y0=782; R=[rect(f,y0,720,zoom=1.) for f in fr]; r=[cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA) for q in [q[:540,:] for q in R]]
        for j in range(3): b[:,w*j//3:w*(j+1)//3]=r[j][:,186+(-6,0,0)[j]:186+(-6,0,0)[j]+w//3]
        for x in (w//3,2*w//3): b[:,x-2:x+2]=1.
        return b
    I=dict(intrinsics=77,pose=77,flow=61,tracking=74,novel=77).get(n,77); im=globals()['s_'+n](I,True); x0,y0,cw=CROP[n]; ch=cw*2/3; M=np.float32([[1,0,-x0],[0,1,-y0]]); q=im[int(y0):int(y0+ch),int(x0):int(x0+cw)]; return np.clip(cv2.resize(q,(w,h),interpolation=cv2.INTER_AREA if cw>=w else cv2.INTER_CUBIC),0,1)
CROP=dict(intrinsics=(70,440,740),pose=(120,350,690),depth=(0,265,810),normals=(60,130,750),detection=(110,85,700),segmentation=(20,100,790),amodal=(60,660,720),counting=(0,235,810),metric=(58,596,752),pose6d=(330,78,480),contact=(150,662,610),flow=(130,215,680),tracking=(100,650,600),novel=(0,560,810))
