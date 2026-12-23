"""Drawing helpers for the skill overlays: everything is drawn at 2x and reduced, sizes are given in clip pixels (810x1440)."""
import numpy as np, cv2, functools
from PIL import Image, ImageDraw, ImageFont, ImageFilter
INTER='/local1/bryanzhou008/3d/bench-site/tasks12/Inter.ttf'; S=2
@functools.lru_cache(None)
def font(px,w=560):
    f=ImageFont.truetype(INTER,int(round(px*S)),layout_engine=ImageFont.Layout.RAQM); f.set_variation_by_axes([min(32,max(14,px*.7)),w]); return f
def ease(u): u=float(np.clip(u,0,1)); return u*u*(3-2*u)
def pop(i,a,d=9): return ease((i-a)/d)
class Ov:
    """RGBA overlay; k scales line widths and text"""
    def __init__(s,w,h,k=1.): s.w,s.h=w,h; s.im=Image.new('RGBA',(w*S,h*S),(0,0,0,0)); s.k=k
    def _box(s,P,m):
        P=np.asarray(P,float).reshape(-1,2)*S; W,H_=s.im.size; x0,y0=np.floor(P.min(0)-m*S-2); x1,y1=np.ceil(P.max(0)+m*S+3); x0,y0=int(max(0,x0)),int(max(0,y0)); x1,y1=int(min(W,x1)),int(min(H_,y1))
        return None if x1<=x0 or y1<=y0 else (x0,y0,x1,y1)
    def _do(s,P,m,a,fn):
        b=s._box(P,m)
        if b is None or a<=0: return
        L=Image.new('RGBA',(b[2]-b[0],b[3]-b[1]),(0,0,0,0)); fn(ImageDraw.Draw(L),b[0],b[1],L)
        if a<1: r=L.split(); L=Image.merge('RGBA',(*r[:3],r[3].point(lambda v:int(v*a))))
        s.im.alpha_composite(L,(b[0],b[1]))
    def line(s,p,col,w=4,a=1.,dash=None,close=False,halo=0,hc=(8,10,14),ha=.55,caps=True):
        p=np.asarray(p,float).reshape(-1,2); p=np.vstack([p,p[:1]]) if close else p; w=w*s.k; hl=halo*s.k
        if a<=0 or len(p)<2 or not np.isfinite(p).all(): return
        segs=[p] if dash is None else dashes(p,dash[0]*s.k,dash[1]*s.k)
        def fn(d,ox,oy,L):
            def st(q,wd,c):
                q=[(float(x*S-ox),float(y*S-oy)) for x,y in q]
                if len(q)<2: return
                d.line(q,fill=c,width=max(1,int(round(wd*S))),joint='curve')
                if caps:
                    r=wd*S/2
                    for x,y in (q[0],q[-1]): d.ellipse((x-r,y-r,x+r,y+r),fill=c)
            if halo:
                for q in segs: st(q,w+2*hl,(*hc,int(255*ha)))
            for q in segs: st(q,w,(*col,255))
        s._do(p,w+hl+2,a,fn)
    def poly(s,p,col,a=.4): s._do(p,2,a,lambda d,ox,oy,L:d.polygon([(float(x*S-ox),float(y*S-oy)) for x,y in p],fill=(*col,255)))
    def disc(s,c,r,col,a=1.,ring=None,rw=3):
        r=r*S*s.k; q=r+rw*S*s.k; x,y=c[0]*S,c[1]*S
        def fn(d,ox,oy,L):
            if ring: d.ellipse((x-q-ox,y-q-oy,x+q-ox,y+q-oy),fill=(*ring,255))
            d.ellipse((x-r-ox,y-r-oy,x+r-ox,y+r-oy),fill=(*col,255))
        s._do([c],q/S+1,a,fn)
    def arrow(s,p,q,col,w=5,a=1.,head=16,halo=0):
        p,q=np.asarray(p,float),np.asarray(q,float); v=q-p; n=np.linalg.norm(v)
        if a<=0 or n<1e-3: return
        v/=n; h=min(head*s.k,n*.75); b=q-v*h; nrm=np.array([-v[1],v[0]]); s.line([p,b+v*h*.2],col,w,a,halo=halo); t=[q,b+nrm*h*.52,b-nrm*h*.52]
        if halo: H_=halo*s.k; s.poly([q+v*H_*1.8,b-v*H_+nrm*(h*.52+H_*1.6),b-v*H_-nrm*(h*.52+H_*1.6)],(8,10,14),.55*a)
        s.poly(t,col,a)
    def tw(s,t,px=40,w=560): return font(px*s.k,w).getlength(t)/S
    def text(s,xy,t,px=40,col=(255,255,255),w=560,anchor='lm',a=1.,shadow=.0):
        f=font(px*s.k,w); n=f.getlength(t)/S
        def fn(d,ox,oy,L):
            at=(xy[0]*S-ox,xy[1]*S-oy)
            if shadow:
                M=Image.new('L',L.size,0); ImageDraw.Draw(M).text((at[0],at[1]+2*S),t,font=f,fill=255,anchor=anchor); g=M.filter(ImageFilter.GaussianBlur(5*S)).point(lambda v:min(255,int(v*2.4*shadow))); K=Image.new('RGBA',L.size,(6,8,12,0)); K.putalpha(g); L.alpha_composite(K)
            d.text(at,t,font=f,fill=(*col,255),anchor=anchor)
        s._do([xy],n+px*s.k+20,a,fn)
    def chip(s,xy,t,col=None,px=38,anchor='mm',a=1.,fill=(13,16,21),fa=.86,tc=(255,255,255),w=560,pad=(15,10),r=11,bw=2.6,dot=None):
        """dark label with a thin coloured border; returns its box"""
        k=s.k; f=font(px*k,w); tw=f.getlength(t)/S; asc=px*k*.727; dx=(px*.62*k+8*k) if dot else 0; bw_=tw+2*pad[0]*k+dx; bh=asc+2*pad[1]*k+px*k*.12; x,y=xy
        x0=x-(0 if anchor[0]=='l' else bw_/2 if anchor[0]=='m' else bw_); y0=y-(0 if anchor[1]=='t' else bh/2 if anchor[1]=='m' else bh)
        def fn(d,ox,oy,L):
            B=(x0*S-ox,y0*S-oy,(x0+bw_)*S-ox,(y0+bh)*S-oy); d.rounded_rectangle(B,r*S*k,fill=(*fill,int(255*fa)),outline=(*col,255) if col else (255,255,255,70),width=int(round((bw if col else 1.4)*S*k)))
            if dot: q=px*.27*k*S; cx=B[0]+(pad[0]*k+px*.27*k)*S; cy=(B[1]+B[3])/2; d.ellipse((cx-q,cy-q,cx+q,cy+q),fill=(*dot,255))
            d.text((B[0]+(pad[0]*k+dx)*S,(B[1]+B[3])/2+asc*S/2),t,font=f,fill=(*tc,255),anchor='ls')
        s._do([(x0,y0),(x0+bw_,y0+bh)],3,a,fn); return (x0,y0,x0+bw_,y0+bh)
    def rgba(s): a=np.asarray(s.im,np.float32)/255; a=a.copy(); a[...,:3]*=a[...,3:]; return cv2.resize(a,(s.w,s.h),interpolation=cv2.INTER_AREA)
    def over(s,base,a=1.): o=s.rgba()*a; return base*(1-o[...,3:])+o[...,:3]
def dashes(p,on,off,phase=0.):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; L=d[-1]; out=[]; t=-phase
    n=max(1,round((L+off)/(on+off))); sc=(L+off)/(n*(on+off)); on,off=on*sc,off*sc
    while t<L-1e-6:
        a,b=max(0,t),min(L,t+on)
        if b>a: k=(d>a)&(d<b); xs=np.r_[a,d[k],b]; out.append(np.c_[np.interp(xs,d,p[:,0]),np.interp(xs,d,p[:,1])])
        t+=on+off
    return out
def blend(base,col,m,a): m=(m*a)[...,None]; return base*(1-m)+np.asarray(col,np.float32)*m
def contours(m,eps=.6,amin=60):
    c,_=cv2.findContours((cv2.GaussianBlur(m.astype(np.float32),(0,0),1.1)>.5).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); out=[]
    for q in c:
        if cv2.contourArea(q)<amin: continue
        q=q[:,0].astype(float); n=len(q); k=np.ones(5)/5; e=np.r_[q[-2:],q,q[:2]]; q=np.c_[np.convolve(e[:,0],k,'valid'),np.convolve(e[:,1],k,'valid')]; out.append(q+.5)
    return out
H=lambda h:tuple(int(h[i:i+2],16) for i in (1,3,5))
