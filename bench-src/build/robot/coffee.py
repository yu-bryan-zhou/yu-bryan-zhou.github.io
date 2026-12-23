"""Coffee v3. Liquid: APIC on a staggered grid with pressure projection (cut-cell walls, sub-cell free surface, surface tension); solids are the moving mug or its broken pieces.
Thin layer on the worktop: height field with inertia, gravity, surface tension and a contact angle, coupled both ways. Runs on one GPU with NVIDIA Warp.
coffee.py CLIP T0 [T1]"""
from scipy.ndimage import gaussian_filter
import warp as wp,numpy as np,json,sys,os,time,math
wp.config.quiet=True; wp.config.mode=os.environ.get('WPMODE','release'); wp.init(); vec3=wp.vec3; dev='cuda:0'
h=float(os.environ.get('HMM','1.25'))*1e-3; PPC=8; GAM=5.5e-5; GR=9.81      # cell size, particles per cell, surface tension / density, gravity
HS=2.2e-4; FD=1e-3; STEP=8e-4       # invisible precursor layer, film cell, bed step treated as an edge
FO=(-.34,-.42); FN=(1000,900)
@wp.struct
class G:
    o:vec3; h:float; nx:int; ny:int; nz:int
@wp.struct
class Sol:
    broken:int; n:int; p:vec3; q:wp.quat; v:vec3; w:vec3; RO:float; RI:float; H:float; ZF:float; RC:float; cx:float
    pp:wp.array(dtype=vec3); pq:wp.array(dtype=wp.quat); pv:wp.array(dtype=vec3); pw:wp.array(dtype=vec3); pc:wp.array(dtype=vec3); so:wp.array(dtype=vec3); sn:wp.array(dtype=wp.vec3i); off:wp.array(dtype=int); pr:wp.array(dtype=float); sdf:wp.array(dtype=float); sh:float
    glass:int; gp:vec3; ft:wp.array2d(dtype=float); fox:float; foy:float; fd:float; usefilm:int
@wp.func
def box2(a:float,b:float)->float: return wp.length(wp.vec2(wp.max(a,0.0),wp.max(b,0.0)))+wp.min(wp.max(a,b),0.0)
@wp.func
def sd_mug(s:Sol,p:vec3)->float:
    r=wp.sqrt(p[0]*p[0]+p[1]*p[1]); o=box2(r-s.RO,wp.abs(p[2]-0.5*s.H)-0.5*s.H); c=box2(r-s.RI+s.RC,s.ZF-p[2]+s.RC)-s.RC
    return wp.max(o,-c)
@wp.func
def foot_r(z:float)->float:      # wine glass foot and stem radius over height
    if z<0.0010: return 0.0303
    if z<0.0026: return 0.0303-(z-0.0010)/0.0016*0.0079
    if z<0.0045: return 0.0224-(z-0.0026)/0.0019*0.0104
    if z<0.0086: return 0.0120-(z-0.0045)/0.0041*0.0063
    if z<0.0170: return 0.0057-(z-0.0086)/0.0084*0.0021
    return 0.0033
@wp.func
def film_top(s:Sol,x:vec3)->float:
    u=(x[0]-s.fox)/s.fd-0.5; v=(x[1]-s.foy)/s.fd-0.5; i=int(wp.floor(u)); j=int(wp.floor(v)); a=u-float(i); b=v-float(j)
    if i<0 or j<0 or i>=s.ft.shape[0]-1 or j>=s.ft.shape[1]-1: return 0.0
    return (1.0-a)*((1.0-b)*s.ft[i,j]+b*s.ft[i,j+1])+a*((1.0-b)*s.ft[i+1,j]+b*s.ft[i+1,j+1])
@wp.func
def piece(s:Sol,i:int,p:vec3)->float:
    y=(p-s.so[i])/s.sh; n=s.sn[i]; m=0.0; q=y
    for a in range(3):
        c=wp.clamp(y[a],0.0,float(n[a]-1)-1e-3); m+=(y[a]-c)*(y[a]-c); q[a]=c
    i0=int(q[0]); j0=int(q[1]); k0=int(q[2]); f=q-vec3(float(i0),float(j0),float(k0)); r=0.0; b=s.off[i]
    for e in range(8):
        di=e&1; dj=(e>>1)&1; dk=(e>>2)&1; w=(f[0] if di==1 else 1.0-f[0])*(f[1] if dj==1 else 1.0-f[1])*(f[2] if dk==1 else 1.0-f[2])
        r+=w*s.sdf[b+((i0+di)*n[1]+(j0+dj))*n[2]+(k0+dk)]
    return r+wp.sqrt(m)*s.sh
@wp.func
def solid(s:Sol,x:vec3)->wp.vec4:      # signed distance to the nearest solid and its velocity there
    d=x[2]; vel=vec3(0.0,0.0,0.0); r0=wp.sqrt(x[0]*x[0]+x[1]*x[1]); d=wp.min(d,box2(r0-0.056,wp.abs(x[2]-0.0025)-0.0025)); xx=x[0]-s.cx; r1=wp.sqrt(xx*xx+x[1]*x[1]); d=wp.min(d,box2(r1-0.050,wp.abs(x[2]-0.003)-0.003))
    if s.usefilm==1: d=wp.min(d,x[2]-film_top(s,x))
    if s.glass==1:
        g=x-s.gp; r=wp.sqrt(g[0]*g[0]+g[1]*g[1]); d=wp.min(d,wp.max((r-foot_r(g[2]))*0.7,g[2]-0.1))
    if s.broken==1:
        for i in range(s.n):
            q=x-s.pp[i]
            if wp.length(q)<s.pr[i]+0.003:
                e=piece(s,i,wp.quat_rotate_inv(s.pq[i],q)+s.pc[i])
                if e<d: d=e; vel=s.pv[i]+wp.cross(s.pw[i],q)
    else:
        q=x-s.p; e=sd_mug(s,wp.quat_rotate_inv(s.q,q))
        if e<d: d=e; vel=s.v+wp.cross(s.w,q)
    return wp.vec4(d,vel[0],vel[1],vel[2])
@wp.func
def sgrad(s:Sol,x:vec3)->vec3:
    e=0.0003; g=vec3(solid(s,x+vec3(e,0.0,0.0))[0]-solid(s,x-vec3(e,0.0,0.0))[0],solid(s,x+vec3(0.0,e,0.0))[0]-solid(s,x-vec3(0.0,e,0.0))[0],solid(s,x+vec3(0.0,0.0,e))[0]-solid(s,x-vec3(0.0,0.0,e))[0])
    return wp.normalize(g)
@wp.func
def bs(t:float)->float:
    a=wp.abs(t)
    if a<0.5: return 0.75-a*a
    if a<1.5: return 0.5*(1.5-a)*(1.5-a)
    return 0.0
@wp.kernel
def k_p2g(g:G,x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),C:wp.array(dtype=wp.mat33),act:wp.array(dtype=int),u:wp.array(dtype=float),m:wp.array(dtype=float),den:wp.array(dtype=float),cnt:wp.array(dtype=int)):
    t=wp.tid(); y=(x[t]-g.o)/g.h; N=g.nx*g.ny*g.nz
    if y[0]<2.0 or y[1]<2.0 or y[2]<1.2 or y[0]>float(g.nx)-3.0 or y[1]>float(g.ny)-3.0 or y[2]>float(g.nz)-3.0:
        act[t]=0; return
    act[t]=1
    for a in range(3):
        s=y-vec3(0.5,0.5,0.5); s[a]=y[a]; i=int(wp.floor(s[0])); j=int(wp.floor(s[1])); k=int(wp.floor(s[2])); f=s-vec3(float(i),float(j),float(k)); c=vec3(C[t][a,0],C[t][a,1],C[t][a,2])
        for e in range(8):
            di=e&1; dj=(e>>1)&1; dk=(e>>2)&1; w=(f[0] if di==1 else 1.0-f[0])*(f[1] if dj==1 else 1.0-f[1])*(f[2] if dk==1 else 1.0-f[2]); q=a*N+((i+di)*g.ny+(j+dj))*g.nz+(k+dk)
            wp.atomic_add(m,q,w); wp.atomic_add(u,q,w*(v[t][a]+wp.dot(c,(vec3(float(di),float(dj),float(dk))-f)*g.h)))
    i=int(y[0]); j=int(y[1]); k=int(y[2]); wp.atomic_add(cnt,(i*g.ny+j)*g.nz+k,1); r=y-vec3(float(i)+0.5,float(j)+0.5,float(k)+0.5)
    for di in range(-1,2):
        for dj in range(-1,2):
            for dk in range(-1,2): wp.atomic_add(den,((i+di)*g.ny+(j+dj))*g.nz+(k+dk),bs(r[0]-float(di))*bs(r[1]-float(dj))*bs(r[2]-float(dk)))
@wp.kernel
def k_norm(u:wp.array(dtype=float),m:wp.array(dtype=float),N:int,gdt:float):
    t=wp.tid(); w=m[t]
    if w>1e-7:
        a=u[t]/w
        if t>=2*N: a-=gdt
        u[t]=a
@wp.kernel
def k_blur(a:wp.array(dtype=float),b:wp.array(dtype=float),st:int,N:int):
    t=wp.tid()
    if t>=st and t<N-st: b[t]=0.25*(a[t-st]+2.0*a[t]+a[t+st])
    else: b[t]=0.0
@wp.kernel
def k_list(g:G,s:Sol,cnt:wp.array(dtype=int),den:wp.array(dtype=float),mp:wp.array(dtype=int),cells:wp.array(dtype=int),c:wp.array(dtype=int),cap:int,rest:float):
    t=wp.tid(); mp[t]=-1; on=cnt[t]; dn=den[t]/rest
    if on==0 and dn>0.12:      # an empty cell cut by a wall and next to liquid is not air, otherwise it drains the liquid
        k=t%g.nz; j=(t//g.nz)%g.ny; i=t//(g.ny*g.nz)
        if i>1 and j>1 and k>0 and i<g.nx-2 and j<g.ny-2 and k<g.nz-2:
            if solid(s,g.o+vec3(float(i)+0.5,float(j)+0.5,float(k)+0.5)*g.h)[0]<0.62*g.h: on=1
    if on>0:
        i=wp.atomic_add(c,0,1)
        if i<cap: cells[i]=t; mp[t]=i
@wp.func
def nrm(d:wp.array(dtype=float),c:int,sx:int,sy:int)->vec3:
    g=vec3(d[c+sx]-d[c-sx],d[c+sy]-d[c-sy],d[c+1]-d[c-1]); return g/(wp.length(g)+0.35)
@wp.func
def curv(d:wp.array(dtype=float),c:int,sx:int,sy:int,hh:float)->float:
    k=-((nrm(d,c+sx,sx,sy)[0]-nrm(d,c-sx,sx,sy)[0])+(nrm(d,c+sy,sx,sy)[1]-nrm(d,c-sy,sx,sy)[1])+(nrm(d,c+1,sx,sy)[2]-nrm(d,c-1,sx,sy)[2]))/(2.0*hh); return wp.clamp(k,-0.6/hh,0.6/hh)
@wp.kernel
def k_asm(g:G,s:Sol,cells:wp.array(dtype=int),mp:wp.array(dtype=int),u:wp.array(dtype=float),den:wp.array(dtype=float),NB:wp.array2d(dtype=int),W:wp.array2d(dtype=float),US:wp.array2d(dtype=float),diag:wp.array(dtype=float),b:wp.array(dtype=float),b2:wp.array(dtype=float),ps:wp.array(dtype=float),dt:float,rest:float,kd:float):
    t=wp.tid(); c=cells[t]; nz=g.nz; ny=g.ny; k=c%nz; j=(c//nz)%ny; i=c//(ny*nz); N=g.nx*ny*nz; st=wp.vec3i(ny*nz,nz,1); xc=g.o+vec3(float(i)+0.5,float(j)+0.5,float(k)+0.5)*g.h; dc=den[c]/rest; r=0.0; dg=0.0; air=0; lo=1.0; P=0.0; wall=0; r2=0.0
    if i>2 and j>2 and k>2 and i<g.nx-3 and j<ny-3 and k<nz-3: P=5.5e-5*curv(den,c,st[0],st[1],g.h)*dt/g.h
    ps[t]=P
    for f in range(6):
        a=f//2; up=f%2; sg=float(2*up-1); xf=xc; xf[a]=xc[a]+sg*0.5*g.h; q=solid(s,xf); w=wp.clamp(0.5+q[0]/g.h,0.0,1.0)
        if w<0.06: w=0.0
        if w>0.0 and w<0.999:
            nb=c+(2*up-1)*st[a]
            if mp[nb]<0:
                xn=xc; xn[a]=xc[a]+sg*g.h
                if solid(s,xn)[0]<0.0: w=0.0      # behind this face is wall, not air
        if w<0.98: wall=1
        uf=u[a*N+c+up*st[a]]; vs=q[1+a]; r-=sg*(w*uf+(1.0-w)*vs); US[t,f]=vs
        if w>0.0:
            n=c+(2*up-1)*st[a]; e=mp[n]
            if e>=0: NB[t,f]=e; W[t,f]=w; dg+=w; lo=wp.min(lo,den[n]/rest)
            else:
                air=1; dn=den[n]/rest; th=0.5
                if dc>0.5 and dn<0.5: th=wp.clamp((dc-0.5)/(dc-dn),0.12,1.0)
                NB[t,f]=-1; W[t,f]=w/th; dg+=w/th; r+=w/th*P
        else: NB[t,f]=-2; W[t,f]=0.0
    if dc>1.0: r2=kd*wp.min(dc-1.0,0.5)*g.h/dt
    elif air==0 and wall==0 and lo>0.7: r2=kd*(dc-1.0)*g.h/dt
    diag[t]=dg+1.0e-3; b[t]=wp.clamp(r,-6.0,6.0); b2[t]=r2      # slight compressibility keeps closed pockets solvable
@wp.kernel
def k_cg0(b:wp.array(dtype=float),diag:wp.array(dtype=float),x:wp.array(dtype=float),r:wp.array(dtype=float),d:wp.array(dtype=float),rz:wp.array(dtype=float),mx:wp.array(dtype=float)):
    t=wp.tid(); x[t]=0.0; r[t]=b[t]; z=b[t]/diag[t]; d[t]=z; wp.atomic_add(rz,0,b[t]*z); wp.atomic_max(mx,0,wp.abs(b[t]))
@wp.kernel
def k_cg1(NB:wp.array2d(dtype=int),W:wp.array2d(dtype=float),diag:wp.array(dtype=float),d:wp.array(dtype=float),Ad:wp.array(dtype=float),dAd:wp.array(dtype=float)):
    t=wp.tid(); s=diag[t]*d[t]
    for f in range(6):
        n=NB[t,f]
        if n>=0: s-=W[t,f]*d[n]
    Ad[t]=s; wp.atomic_add(dAd,0,s*d[t])
@wp.kernel
def k_cg2(diag:wp.array(dtype=float),x:wp.array(dtype=float),r:wp.array(dtype=float),d:wp.array(dtype=float),Ad:wp.array(dtype=float),rz:wp.array(dtype=float),dAd:wp.array(dtype=float),rn:wp.array(dtype=float),mx:wp.array(dtype=float)):
    t=wp.tid(); al=rz[0]/(dAd[0]+1e-30); x[t]=x[t]+al*d[t]; q=r[t]-al*Ad[t]; r[t]=q; wp.atomic_add(rn,0,q*q/diag[t]); wp.atomic_max(mx,0,wp.abs(q))
@wp.kernel
def k_cg3(diag:wp.array(dtype=float),r:wp.array(dtype=float),d:wp.array(dtype=float),rz:wp.array(dtype=float),rn:wp.array(dtype=float)):
    t=wp.tid(); d[t]=r[t]/diag[t]+rn[0]/(rz[0]+1e-30)*d[t]
@wp.kernel
def k_app(g:G,cells:wp.array(dtype=int),u:wp.array(dtype=float),NB:wp.array2d(dtype=int),W:wp.array2d(dtype=float),US:wp.array2d(dtype=float),p:wp.array(dtype=float),ps:wp.array(dtype=float)):
    t=wp.tid(); c=cells[t]; N=g.nx*g.ny*g.nz; st=wp.vec3i(g.ny*g.nz,g.nz,1)
    for f in range(6):
        a=f//2; up=f%2; e=a*N+c+up*st[a]; n=NB[t,f]
        if n==-2: u[e]=US[t,f]
        elif n>=0:
            if up==0: u[e]=u[e]-(p[t]-p[n])
        else:
            th=1.0; th=wp.min(8.0,wp.max(1.0,W[t,f])); s=float(1-2*up); u[e]=u[e]-s*(p[t]-ps[t])*th
@wp.kernel
def k_app2(g:G,cells:wp.array(dtype=int),ud:wp.array(dtype=float),NB:wp.array2d(dtype=int),W:wp.array2d(dtype=float),p:wp.array(dtype=float)):
    t=wp.tid(); c=cells[t]; N=g.nx*g.ny*g.nz; st=wp.vec3i(g.ny*g.nz,g.nz,1)
    for f in range(6):
        a=f//2; up=f%2; e=a*N+c+up*st[a]; n=NB[t,f]
        if n>=0:
            if up==0: ud[e]=-(p[t]-p[n])
        elif n==-1: ud[e]=float(2*up-1)*p[t]*wp.min(3.0,wp.max(1.0,W[t,f]))
@wp.kernel
def k_g2p(g:G,s:Sol,x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),C:wp.array(dtype=wp.mat33),act:wp.array(dtype=int),u:wp.array(dtype=float),ud:wp.array(dtype=float),dt:float,damp:float):
    t=wp.tid(); N=g.nx*g.ny*g.nz; vn=vec3(0.0,0.0,0.0); vd=vec3(0.0,0.0,0.0); c0=vec3(0.0,0.0,0.0); c1=c0; c2=c0
    if act[t]==1:
        y=(x[t]-g.o)/g.h
        for a in range(3):
            q=y-vec3(0.5,0.5,0.5); q[a]=y[a]; i=int(wp.floor(q[0])); j=int(wp.floor(q[1])); k=int(wp.floor(q[2])); f=q-vec3(float(i),float(j),float(k)); sm=0.0; sd=0.0; gr=vec3(0.0,0.0,0.0)
            for e in range(8):
                di=e&1; dj=(e>>1)&1; dk=(e>>2)&1; wx=f[0] if di==1 else 1.0-f[0]; wy=f[1] if dj==1 else 1.0-f[1]; wz=f[2] if dk==1 else 1.0-f[2]; b=a*N+((i+di)*g.ny+(j+dj))*g.nz+(k+dk)
                uu=u[b]; sm+=wx*wy*wz*uu; sd+=wx*wy*wz*ud[b]; gr+=vec3((1.0 if di==1 else -1.0)*wy*wz,(1.0 if dj==1 else -1.0)*wx*wz,(1.0 if dk==1 else -1.0)*wx*wy)*uu
            vn[a]=sm; vd[a]=sd
            if a==0: c0=gr
            elif a==1: c1=gr
            else: c2=gr
        C[t]=wp.matrix_from_rows(c0,c1,c2)*(damp/g.h)
    else: vn=v[t]-vec3(0.0,0.0,9.81*dt); C[t]=wp.mat33(0.0)
    l=wp.length(vn)
    if l>3.2: vn=vn*(3.2/l)
    ld=wp.length(vd)*dt
    if ld>0.12*g.h: vd=vd*(0.12*g.h/ld)
    xn=x[t]+(vn+vd)*dt; sq=solid(s,xn); mg=0.15*g.h
    if sq[0]<mg:
        nn=sgrad(s,xn); xn=xn+nn*(mg-sq[0]); vs=vec3(sq[1],sq[2],sq[3]); r=wp.dot(vn-vs,nn)
        if r<0.0: vn=vn-nn*r
    if xn[2]<1e-4: xn[2]=1e-4
    if act[t]==1 and s.usefilm==1:      # friction in the lowest 6 mm of a stream running over the worktop
        zz=xn[2]-film_top(s,xn)
        if zz<0.006: fr=1.0/(1.0+dt*(2.5+4.0*wp.length(vn))); vn=vec3(vn[0]*fr,vn[1]*fr,vn[2])
    if act[t]==1 and s.usefilm==1 and s.broken==1 and sq[0]<0.003 and xn[2]-film_top(s,xn)>sq[0]+0.0015:      # what is left on a piece of the mug sticks to it: thin-layer drag and the pinning of the contact line
        vs=vec3(sq[1],sq[2],sq[3]); rv=vn-vs; l2=wp.length(rv)
        if l2>1e-6: vn=vs+rv*wp.max(0.0,1.0/(1.0+3.0*dt)-2.5*dt/l2)
    x[t]=xn; v[t]=vn
# ---- thin layer
@wp.kernel
def f_dep3(s:Sol,x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),mul:wp.array(dtype=float),d3:wp.array2d(dtype=float),imp:wp.array2d(dtype=float),pv:float,dt:float):
    t=wp.tid(); p=x[t]; u=(p[0]-s.fox)/s.fd; w=(p[1]-s.foy)/s.fd; i=int(u); j=int(w)
    if p[2]<0.030 and i>1 and j>1 and i<d3.shape[0]-2 and j<d3.shape[1]-2:
        if s.broken==0:
            q=wp.quat_rotate_inv(s.q,p-s.p)
            if q[0]*q[0]+q[1]*q[1]<s.RO*s.RO and q[2]>0.0 and q[2]<s.H: return
        if mul[t]>1.5 or held(s,p,s.ft[i,j])==1: return
        wp.atomic_add(d3,i,j,pv/(s.fd*s.fd))
@wp.kernel
def f_blur(a:wp.array2d(dtype=float),b:wp.array2d(dtype=float),ax:int):
    i,j=wp.tid()
    if i<3 or j<3 or i>=a.shape[0]-3 or j>=a.shape[1]-3: b[i,j]=0.0; return
    if ax==0: b[i,j]=0.0625*(a[i-2,j]+a[i+2,j])+0.25*(a[i-1,j]+a[i+1,j])+0.375*a[i,j]
    else: b[i,j]=0.0625*(a[i,j-2]+a[i,j+2])+0.25*(a[i,j-1]+a[i,j+1])+0.375*a[i,j]
@wp.kernel
def f_join(s:Sol,g:G,x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),act:wp.array(dtype=int),den:wp.array(dtype=float),hf:wp.array2d(dtype=float),d3:wp.array2d(dtype=float),keep:wp.array(dtype=int),mul:wp.array(dtype=float),add:wp.array2d(dtype=float),mx:wp.array2d(dtype=float),my:wp.array2d(dtype=float),imp:wp.array2d(dtype=float),pv:float,dt:float,seed:int,rest:float):
    t=wp.tid(); p=x[t]; u=(p[0]-s.fox)/s.fd; w=(p[1]-s.foy)/s.fd; i=int(u); j=int(w)
    if keep[t]!=1: return
    if i<3 or j<3 or i>=hf.shape[0]-3 or j>=hf.shape[1]-3:
        if p[2]<0.003: keep[t]=0
        return
    z=p[2]-s.ft[i,j]
    dn=0.0; r=wp.rand_init(seed+77,t)
    if act[t]==1: y=(p-g.o)/g.h; dn=den[(int(y[0])*g.ny+int(y[1]))*g.nz+int(y[2])]/rest
    over=0
    if s.broken==1 and dn>2.0 and z<0.012 and wp.randf(r)<0.5*(1.0-2.0/dn): over=1      # liquid squeezed under a piece goes to the layer
    if z>0.0026 and over==0: return
    if s.broken==0:
        q=wp.quat_rotate_inv(s.q,p-s.p)
        if q[0]*q[0]+q[1]*q[1]<(s.RI+0.001)*(s.RI+0.001) and q[2]>0.0 and q[2]<s.H-0.001: return
    lone=dn<0.06 or mul[t]>1.5; go=over
    if d3[i,j]+hf[i,j]<0.0046 and wp.abs(v[t][2])<0.5 and wp.randf(r)<dt/0.010: go=1
    if lone and z<0.0010:
        if hf[i,j]<0.0006 and d3[i,j]<0.0003: keep[t]=-1; return      # a separate drop that landed on dry stone
        go=1
    if go==1:
        keep[t]=0; a=u-float(i)-0.5; b=w-float(j)-0.5
        for di in range(-1,2):
            for dj in range(-1,2):
                c=bs(a-float(di))*bs(b-float(dj))*pv*mul[t]/(s.fd*s.fd); wp.atomic_add(add,i+di,j+dj,c); wp.atomic_add(mx,i+di,j+dj,c*v[t][0]); wp.atomic_add(my,i+di,j+dj,c*v[t][1]); wp.atomic_add(imp,i+di,j+dj,c*wp.max(0.0,-v[t][2])/dt)
@wp.kernel
def f_add(hf:wp.array2d(dtype=float),fu:wp.array2d(dtype=float),fv:wp.array2d(dtype=float),add:wp.array2d(dtype=float),mx:wp.array2d(dtype=float),my:wp.array2d(dtype=float),du:wp.array2d(dtype=float),dv:wp.array2d(dtype=float)):
    i,j=wp.tid(); du[i,j]=0.0; dv[i,j]=0.0
    if i<1 or j<1 or add[i,j]<=0.0: return
    a=add[i,j]; H=hf[i,j]; uc=0.5*(fu[i-1,j]+fu[i,j]); vc=0.5*(fv[i,j-1]+fv[i,j]); du[i,j]=(H*uc+mx[i,j])/(H+a)-uc; dv[i,j]=(H*vc+my[i,j])/(H+a)-vc; hf[i,j]=H+a
@wp.kernel
def f_add2(fu:wp.array2d(dtype=float),fv:wp.array2d(dtype=float),du:wp.array2d(dtype=float),dv:wp.array2d(dtype=float)):
    i,j=wp.tid()
    if i<fu.shape[0]-1 and j<fu.shape[1]-1: fu[i,j]=fu[i,j]+0.5*(du[i,j]+du[i+1,j]); fv[i,j]=fv[i,j]+0.5*(dv[i,j]+dv[i,j+1])
@wp.func
def en(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),i:int,j:int,b:float,e:float)->float:
    bb=bed[i,j]
    if wp.abs(bb-b)>8e-4: return e
    return bb+hf[i,j]
@wp.kernel
def f_phi(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),d3:wp.array2d(dtype=float),imp:wp.array2d(dtype=float),A:wp.array2d(dtype=float),Phi:wp.array2d(dtype=float),hs:float,dx:float):
    i,j=wp.tid()
    if i<1 or j<1 or i>=hf.shape[0]-1 or j>=hf.shape[1]-1: Phi[i,j]=0.0; return
    b=bed[i,j]; H=hf[i,j]; e=b+H; E=en(hf,bed,i+1,j,b,e); Wt=en(hf,bed,i-1,j,b,e); N=en(hf,bed,i,j+1,b,e); S=en(hf,bed,i,j-1,b,e); dg=en(hf,bed,i+1,j+1,b,e)+en(hf,bed,i-1,j+1,b,e)+en(hf,bed,i+1,j-1,b,e)+en(hf,bed,i-1,j-1,b,e)
    lap=(4.0*(E+Wt+N+S)+dg-20.0*e)/(6.0*dx*dx); gx=(E-Wt)/(2.0*dx); gy=(N-S)/(2.0*dx); q=1.0+gx*gx+gy*gy; k=lap/(q*wp.sqrt(q)); r=hs/wp.max(H,0.45*hs)
    Phi[i,j]=9.81*(e+d3[i,j])+imp[i,j]-5.5e-5*k-A[i,j]*(r*r*r-r*r)
@wp.kernel
def f_vel(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),Phi:wp.array2d(dtype=float),fu:wp.array2d(dtype=float),fv:wp.array2d(dtype=float),nu_:wp.array2d(dtype=float),nv_:wp.array2d(dtype=float),hs:float,dx:float,dt:float):
    i,j=wp.tid()
    if i<2 or j<2 or i>=hf.shape[0]-3 or j>=hf.shape[1]-3: nu_[i,j]=0.0; nv_[i,j]=0.0; return
    for a in range(2):
        ii=i+1-a; jj=j+a; b=bed[i,j]; br=bed[ii,jj]; H=hf[i,j]; Hr=hf[ii,jj]; bm=wp.max(b,br); el=b+H; er=br+Hr; uu=fu[i,j]; vv=fv[i,j]; U=uu if a==0 else vv; un=0.0
        if wp.abs(b-br)>8e-4:
            if wp.max(el,er)<bm+3.0*hs: 
                if a==0: nu_[i,j]=0.0
                else: nv_[i,j]=0.0
                continue
            gr=9.81*(wp.max(er,bm)-wp.max(el,bm))
        else: gr=Phi[ii,jj]-Phi[i,j]
        if a==0:
            w=0.25*(fv[i,j]+fv[i+1,j]+fv[i,j-1]+fv[i+1,j-1]); ax=(U-fu[i-1,j]) if U>0.0 else (fu[i+1,j]-U); ay=(U-fu[i,j-1]) if w>0.0 else (fu[i,j+1]-U); un=U-dt/dx*(U*ax+w*ay)
        else:
            w=0.25*(fu[i,j]+fu[i,j+1]+fu[i-1,j]+fu[i-1,j+1]); ay=(U-fv[i,j-1]) if U>0.0 else (fv[i,j+1]-U); ax=(U-fv[i-1,j]) if w>0.0 else (fv[i+1,j]-U); un=U-dt/dx*(U*ay+w*ax)
        hb=wp.max(0.5*(H+Hr),hs); lo=wp.min(H,Hr); hi=wp.max(H,Hr); line=lo<5e-4 and hi>8e-4; c=3.0+3.0e-6*1.4/(hb*hb)+0.024*wp.abs(un)/hb
        if line: c+=20.0
        un=(un-dt*gr/dx)/(1.0+dt*c)
        if line and un*un+w*w<4.0e-6: un=0.0
        un=wp.clamp(un,-1.6,1.6)
        if a==0: nu_[i,j]=un
        else: nv_[i,j]=un
@wp.func
def flux(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),U:float,i:int,j:int,ii:int,jj:int)->float:
    b=bed[i,j]; br=bed[ii,jj]; hl=hf[i,j]; hr=hf[ii,jj]      # locals: Warp loads both sides of a conditional expression
    if wp.abs(b-br)>8e-4:
        bm=wp.max(b,br); d=(b+hl-bm) if U>0.0 else (br+hr-bm); return U*wp.max(d,0.0)
    return U*(hl if U>0.0 else hr)
@wp.kernel
def f_lim(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),fu:wp.array2d(dtype=float),fv:wp.array2d(dtype=float),K:wp.array2d(dtype=float),hs:float,dt:float,dx:float):
    i,j=wp.tid(); K[i,j]=0.0
    if i<1 or j<1 or i>=hf.shape[0]-1 or j>=hf.shape[1]-1: return
    o=wp.max(flux(hf,bed,fu[i,j],i,j,i+1,j),0.0)+wp.max(-flux(hf,bed,fu[i-1,j],i-1,j,i,j),0.0)+wp.max(flux(hf,bed,fv[i,j],i,j,i,j+1),0.0)+wp.max(-flux(hf,bed,fv[i,j-1],i,j-1,i,j),0.0)
    K[i,j]=wp.min(1.0,wp.max(hf[i,j]-0.4*hs,0.0)/(o*dt/dx+1e-12))
@wp.kernel
def f_upd(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),fu:wp.array2d(dtype=float),fv:wp.array2d(dtype=float),K:wp.array2d(dtype=float),hn:wp.array2d(dtype=float),wet:wp.array2d(dtype=float),A:wp.array2d(dtype=float),Aa:wp.array2d(dtype=float),Ar:float,dt:float,dx:float):
    i,j=wp.tid()
    if i<1 or j<1 or i>=hf.shape[0]-1 or j>=hf.shape[1]-1: hn[i,j]=hf[i,j]; return
    s=0.0; k0=K[i,j]; ke=K[i+1,j]; kw=K[i-1,j]; kn=K[i,j+1]; ks=K[i,j-1]
    q0=flux(hf,bed,fu[i,j],i,j,i+1,j); q1=flux(hf,bed,fu[i-1,j],i-1,j,i,j); q2=flux(hf,bed,fv[i,j],i,j,i,j+1); q3=flux(hf,bed,fv[i,j-1],i,j-1,i,j)
    s=q1*(kw if q1>0.0 else k0)-q0*(k0 if q0>0.0 else ke)+q3*(ks if q3>0.0 else k0)-q2*(k0 if q2>0.0 else kn)
    H=hf[i,j]+s*dt/dx; hn[i,j]=H
    if H>1.1e-3: wet[i,j]=wp.min(1.0,wet[i,j]+dt*12.0)
    A[i,j]=Aa[i,j]+(Ar-Aa[i,j])*wet[i,j]
@wp.kernel
def f_top(hf:wp.array2d(dtype=float),bed:wp.array2d(dtype=float),ft:wp.array2d(dtype=float),hs:float):
    i,j=wp.tid(); ft[i,j]=bed[i,j]+wp.max(hf[i,j]-1.6*hs,0.0)
@wp.func
def held(s:Sol,p:vec3,top:float)->int:      # 1 when a piece of the mug lies between the particle and the worktop
    if s.broken==0: return 0
    for i in range(s.n):
        q=p-s.pp[i]
        if q[0]*q[0]+q[1]*q[1]<s.pr[i]*s.pr[i]:
            for a in range(1,6):
                z=p[2]-(p[2]-top)*float(a)/6.0; y=vec3(p[0],p[1],z)
                if piece(s,i,wp.quat_rotate_inv(s.pq[i],y-s.pp[i])+s.pc[i])<0.0: return 1
    return 0
@wp.kernel
def k_drops(g:G,x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),act:wp.array(dtype=int),den:wp.array(dtype=float),mul:wp.array(dtype=float),age:wp.array(dtype=float),keep:wp.array(dtype=int),rest:float,dt:float,seed:int,s:Sol,E0:float,pv:float):
    t=wp.tid(); keep[t]=1; dn=0.0; p=x[t]
    if act[t]==1:
        y=(p-g.o)/g.h; i=int(y[0]); j=int(y[1]); k=int(y[2])
        if i>0 and j>0 and k>0 and i<g.nx-1 and j<g.ny-1 and k<g.nz-1: dn=den[(i*g.ny+j)*g.nz+k]/rest
    if s.broken==1:      # no jet above the energy of the fall
        w=v[t]; hs=wp.sqrt(w[0]*w[0]+w[1]*w[1]); hm=wp.sqrt(2.0*E0)*0.85
        if hs>hm: q1=1.0/(1.0+dt*40.0*(hs/hm-1.0)); w[0]=w[0]*q1; w[1]=w[1]*q1
        ex=(0.5*w[2]*w[2]+9.81*p[2])/E0-1.0
        if ex>-0.35 and w[2]>0.0: w[2]=w[2]/(1.0+dt*60.0*(ex+0.35))
        v[t]=w
    if mul[t]>1.5: return
    if dn<0.045: age[t]=age[t]+dt
    else: age[t]=0.0
    if age[t]>0.010:
        r=wp.rand_init(seed,t); u=wp.randf(r); M=wp.max(4.0e-9*wp.exp(2.4*u*u)/pv,2.0); q=wp.randf(r)*2.2
        if q*M<1.0: mul[t]=M
        else: keep[t]=-2
@wp.kernel
def k_mv1(i:wp.array(dtype=int),a:wp.array(dtype=float),b:wp.array(dtype=float)): t=wp.tid(); b[t]=a[i[t]]
@wp.kernel
def k_maxv(x:wp.array(dtype=vec3),v:wp.array(dtype=vec3),act:wp.array(dtype=int),m:wp.array(dtype=float)):
    t=wp.tid()
    if act[t]==1: wp.atomic_max(m,0,wp.length(v[t]))
@wp.kernel
def k_mv3(i:wp.array(dtype=int),a:wp.array(dtype=vec3),b:wp.array(dtype=vec3)): t=wp.tid(); b[t]=a[i[t]]
@wp.kernel
def k_mvm(i:wp.array(dtype=int),a:wp.array(dtype=wp.mat33),b:wp.array(dtype=wp.mat33)): t=wp.tid(); b[t]=a[i[t]]

def quat_np(q): return wp.quat(float(q[1]),float(q[2]),float(q[3]),float(q[0]))      # MuJoCo wxyz to Warp xyzw
class Scene:
    """Poses of the mug, the glass and the broken pieces over time, as solids for the liquid."""
    def __init__(S,clip):
        D=json.load(open(f'out/{clip}.json')); S.D=D; S.fr=D['fr']; K=D['P']['sc']; S.K=K; S.TT=np.array([f['t'] for f in S.fr]); S.PP=np.array([f['mug'] for f in S.fr]); s=Sol(); S.s=s; s.RO=.041*K; s.RI=(.041-.0048)*K; s.H=.095*K; s.ZF=.012*K; s.RC=.010*K; s.cx=D['cx']; s.broken=0; s.n=0
        s.glass=1 if abs(1-(1-2*(S.fr[-1]['glass'][4]**2+S.fr[-1]['glass'][5]**2)))<.05 else 0; s.gp=vec3(*[float(v) for v in S.fr[-1]['glass'][:3]]); f=f'out/{clip}_mugsh.npz'; S.TB=99.
        if os.path.exists(f):
            Z=np.load(f); M=np.load(f"mesh/{Z['mesh']}.npz"); S.TB=float(Z['t0']); S.pose=Z['pose']; n=len(Z['C']); s.n=n; sn=M['sn']; off=np.r_[0,np.cumsum(sn.prod(1))][:-1]; s.pc=wp.array(Z['C'].astype(np.float32),dtype=vec3,device=dev); s.so=wp.array(M['so'].astype(np.float32),dtype=vec3,device=dev); s.sn=wp.array(sn.astype(np.int32),dtype=wp.vec3i,device=dev); s.off=wp.array(off.astype(np.int32),dtype=int,device=dev); s.sdf=wp.array(M['sdf'],dtype=float,device=dev); s.sh=float(M['sh']); vi=np.r_[0,np.cumsum(M['nv'])]; s.pr=wp.array(np.array([np.linalg.norm(M['V'][vi[i]:vi[i+1]]-Z['C'][i],axis=1).max() for i in range(n)],np.float32),dtype=float,device=dev)
    def at(S,t):
        s=S.s
        if t>=S.TB:
            j=(t-S.TB)/.005; a=int(np.clip(math.floor(j),0,len(S.pose)-2)); f=float(np.clip(j-a,0,1)); A,B=S.pose[a],S.pose[a+1]; sg=np.sign((A[:,3:]*B[:,3:]).sum(1,keepdims=True)); q=A[:,3:]*(1-f)+B[:,3:]*sg*f; q/=np.linalg.norm(q,axis=1,keepdims=True); p=A[:,:3]*(1-f)+B[:,:3]*f; v=(B[:,:3]-A[:,:3])/.005; dq=(B[:,3:]*sg-A[:,3:])/.005; w_=2*np.stack([-dq[:,0]*q[:,1]+dq[:,1]*q[:,0]-dq[:,2]*q[:,3]+dq[:,3]*q[:,2],-dq[:,0]*q[:,2]+dq[:,1]*q[:,3]+dq[:,2]*q[:,0]-dq[:,3]*q[:,1],-dq[:,0]*q[:,3]-dq[:,1]*q[:,2]+dq[:,2]*q[:,1]+dq[:,3]*q[:,0]],1)
            s.broken=1; s.pp=wp.array(p.astype(np.float32),dtype=vec3,device=dev); s.pq=wp.array(q[:,[1,2,3,0]].astype(np.float32),dtype=wp.quat,device=dev); vn_=np.linalg.norm(v,axis=1,keepdims=True); v=v*np.minimum(1,1.6/np.maximum(vn_,1e-6)); wn_=np.linalg.norm(w_,axis=1,keepdims=True); w_=w_*np.minimum(1,30/np.maximum(wn_,1e-6)); s.pv=wp.array(v.astype(np.float32),dtype=vec3,device=dev); s.pw=wp.array(w_.astype(np.float32),dtype=vec3,device=dev)
        else:
            k=int(np.clip(np.searchsorted(S.TT,t,'right')-1,0,len(S.TT)-2)); f=np.clip((t-S.TT[k])/(S.TT[k+1]-S.TT[k]),0,1); a,b=S.PP[k],S.PP[k+1]; sg=np.sign(a[3:]@b[3:]); q=a[3:]*(1-f)+b[3:]*sg*f; q/=np.linalg.norm(q); dt=S.TT[k+1]-S.TT[k]; v=(b[:3]-a[:3])/dt; d=(b[3:]*sg-a[3:])/dt; w=2*np.array([-d[0]*q[1]+d[1]*q[0]-d[2]*q[3]+d[3]*q[2],-d[0]*q[2]+d[1]*q[3]+d[2]*q[0]-d[3]*q[1],-d[0]*q[3]-d[1]*q[2]+d[2]*q[1]+d[3]*q[0]]); p=a[:3]*(1-f)+b[:3]*f
            s.broken=0; s.p=vec3(*map(float,p)); s.q=quat_np(q); s.v=vec3(*map(float,v)); s.w=vec3(*map(float,w))
        return s
def bed_of(S):
    X=FO[0]+(np.arange(FN[0])+.5)*FD; Y=FO[1]+(np.arange(FN[1])+.5)*FD; X,Y=np.meshgrid(X,Y,indexing='ij'); b=np.where(np.hypot(X,Y)<.056,.005,0.); b=np.where(np.hypot(X-S.D['cx'],Y)<.050,.006,b)
    if S.s.glass==1: r=np.hypot(X-S.s.gp[0],Y-S.s.gp[1]); b=np.maximum(b,np.interp(r,[.0033,.0036,.0057,.0120,.0224,.0303,.03031],[.03,.017,.0086,.0045,.0026,.0010,0.]))
    return b.astype(np.float32),X,Y
LEVEL={1.:.055,1.2:.0445}      # coffee level in the mug
def main():
    clip=sys.argv[1]; t0=float(sys.argv[2]); S=Scene(clip); T1=float(sys.argv[3]) if len(sys.argv)>3 else S.fr[-1]['t']; K=S.K; LV=LEVEL[round(K,1)]; s=S.at(t0); s.fox,s.foy=FO; s.fd=FD; s.usefilm=1
    bed,X,Y=bed_of(S); rng=np.random.default_rng(0); ws=wp.array2d
    f2=lambda a=None: wp.array(a,dtype=float,ndim=2,device=dev) if a is not None else wp.zeros(FN,dtype=float,device=dev)
    B=f2(bed); s.ft=f2(bed); hf=f2(np.full(FN,HS,np.float32)); hn=f2(); fu,fv,gu,gv=f2(),f2(),f2(),f2(); Phi,Kl,d3,d3b,imp,impb,add,mx,my,du,dv,wet=[f2() for _ in range(12)]
    # the stone is never equally clean: the advancing contact angle varies from place to place
    ph=rng.uniform(0,6.28,12); nz=lambda sg:(lambda q:q/q.std())(gaussian_filter(rng.normal(size=X.shape),sg,mode='wrap')); th=np.radians(np.clip(float(os.environ.get('CA','82'))+3*nz(2.6)+4*nz(7.)+4*nz(18.),62,104)); Aa=f2((2*GAM*(1-np.cos(th))/HS).astype(np.float32)); Ar=float(2*GAM*(1-math.cos(math.radians(24)))/HS); A=f2(Aa.numpy())
    sp=h/2; RI,ZF=s.RI,s.ZF; gx=np.arange(-RI,RI,sp); gz=np.arange(ZF+sp*.5,LV,sp); L=np.stack(np.meshgrid(gx,gx,gz,indexing='ij'),-1).reshape(-1,3); L=L+rng.uniform(-.22,.22,L.shape)*sp; r=np.hypot(L[:,0],L[:,1]); rc=s.RC; q=np.stack([r-RI+rc,ZF-L[:,2]+rc],1); cv=np.hypot(np.maximum(q[:,0],0),np.maximum(q[:,1],0))+np.minimum(q.max(1),0)-rc; L=L[cv<-.15*h]; pv=sp**3
    p0=np.array([s.p[0],s.p[1],s.p[2]]); qq=[s.q[3],s.q[0],s.q[1],s.q[2]]; w_,x_,y_,z_=qq; R=np.array([[1-2*(y_*y_+z_*z_),2*(x_*y_-w_*z_),2*(x_*z_+w_*y_)],[2*(x_*y_+w_*z_),1-2*(x_*x_+z_*z_),2*(y_*z_-w_*x_)],[2*(x_*z_-w_*y_),2*(y_*z_+w_*x_),1-2*(x_*x_+y_*y_)]])
    n=len(L); x=wp.array((L@R.T+p0).astype(np.float32),dtype=vec3,device=dev); ang=np.array([s.w[0],s.w[1],s.w[2]]); v=wp.array((np.array([s.v[0],s.v[1],s.v[2]])+np.cross(ang,L@R.T)).astype(np.float32),dtype=vec3,device=dev); C=wp.zeros(n,dtype=wp.mat33,device=dev); act=wp.zeros(n,dtype=int,device=dev); keep=wp.zeros(n,dtype=int,device=dev); mul=wp.full(n,1.,dtype=float,device=dev); age=wp.zeros(n,dtype=float,device=dev); E0=float(os.environ.get('E0','.95')); print(clip,'particles',n,'ml %.0f'%(n*pv*1e6),'cells',h,flush=True)
    CAPG=int(3.2e7); CAP=int(1.6e6); u=wp.zeros(3*CAPG,dtype=float,device=dev); m=wp.zeros(3*CAPG,dtype=float,device=dev); ud=wp.zeros(3*CAPG,dtype=float,device=dev); den=wp.zeros(CAPG,dtype=float,device=dev); tmp=wp.zeros(CAPG,dtype=float,device=dev); cnt=wp.zeros(CAPG,dtype=int,device=dev); mp=wp.zeros(CAPG,dtype=int,device=dev); cells=wp.zeros(CAP,dtype=int,device=dev); c1=wp.zeros(1,dtype=int,device=dev)
    NB=wp.zeros((CAP,6),dtype=int,device=dev); W=wp.zeros((CAP,6),dtype=float,device=dev); US=wp.zeros((CAP,6),dtype=float,device=dev); z1=lambda:wp.zeros(CAP,dtype=float,device=dev); diag,b,b2,ps,p,r_,d,Ad=[z1() for _ in range(8)]; sc=lambda:wp.zeros(1,dtype=float,device=dev); rz,dAd,rn,mxr=sc(),sc(),sc(),sc(); vm=sc()
    s_bed=lambda q: float(bed[int(np.clip((q[0]-FO[0])/FD,0,FN[0]-1)),int(np.clip((q[1]-FO[1])/FD,0,FN[1]-1))])
    beads=np.zeros((0,4)); out=os.environ.get('OUTD') or f'out/{clip}_fl'; os.makedirs(out,exist_ok=True); t=t0; step=0; nf=int(math.ceil(t0*30-1e-6)); T=time.time(); vmax=.1; its=0; DBG=os.environ.get('DBG'); DB2=float(os.environ.get('DB2','0')); dbg=[0]*5
    def Lc(k,dim,inp):
        wp.launch(k,dim=dim,inputs=inp,device=dev)
        if DBG: wp.synchronize_device(dev); print(k.key,wp._src.context.runtime.get_error_string()[:80],flush=True)
    while t<T1+1e-9 and n>0 or t<T1+1e-9:
        if t>=nf/30-1e-6:
            np.savez(f'{out}/{nf:04d}.npz',t=t,x=x.numpy()[:n].astype(np.float32),v=v.numpy()[:n].astype(np.float16),act=act.numpy()[:n].astype(np.int8),mul=mul.numpy()[:n].astype(np.float16),hf=hf.numpy().astype(np.float32),fu=fu.numpy().astype(np.float16),fv=fv.numpy().astype(np.float16),beads=beads.astype(np.float32),pv=pv)
            if nf%5==0: hh=hf.numpy(); print(clip,'f%d t%.3f n%d vmax %.2f film ml %.0f max mm %.1f area cm2 %.0f beads %d cg %.0f ms/step %.0f'%(nf,t,n,vmax,(hh-HS).clip(0).sum()*FD*FD*1e6,hh.max()*1e3,(hh>HS+2e-4).sum()*FD*FD*1e4,len(beads),its/max(step,1),(time.time()-T)/max(step,1)*1e3),flush=True)
            # small dry holes enclosed by the puddle close: their stone counts as wet
            from scipy.ndimage import label,binary_dilation
            hh=hf.numpy(); lab,k_=label(hh<HS+3e-4)
            if k_>1:
                cn=np.bincount(lab.ravel()); ok_=np.nonzero((cn<450)&(np.arange(len(cn))>0))[0]
                if len(ok_): wt=wet.numpy(); wt[binary_dilation(np.isin(lab,ok_),iterations=3)]=1.; wet=f2(wt.astype(np.float32))
            nf+=1
            if t>=T1-1e-6: break
        dt=min(1/520,max(1/2600,1.7*h/max(vmax,.05))); dt=min(dt,max(nf/30-t,1e-4)); s=S.at(t+dt)
        if n>0:
            xs=x.numpy()[:n:7] if n>7000 else x.numpy()[:n]; lo=np.percentile(xs,.15,axis=0)-.012 if n>3000 else xs.min(0)-.006; hi=np.percentile(xs,99.85,axis=0)+.012 if n>3000 else xs.max(0)+.006; lo[2]=-3*h; k0=np.floor(lo/h).astype(int); k1=np.ceil(hi/h).astype(int)+3; dims=k1-k0
            if dims.prod()>CAPG: dims=(dims*(CAPG/dims.prod())**(1/3)).astype(int)
            g=G(); g.o=vec3(*[float(q) for q in k0*h]); g.h=h; g.nx,g.ny,g.nz=[int(q) for q in dims]; N=int(dims.prod()); st=[g.ny*g.nz,g.nz,1]
            u[:3*N].zero_(); m[:3*N].zero_(); ud[:3*N].zero_(); den[:N].zero_(); cnt[:N].zero_()
            Lc(k_p2g,n,[g,x,v,C,act,u,m,den,cnt]); Lc(k_norm,3*N,[u,m,N,GR*dt])
            for q in st: Lc(k_blur,N,[den,tmp,q,N]); den,tmp=tmp,den
            c1.zero_(); Lc(k_list,N,[g,s,cnt,den,mp,cells,c1,CAP,float(PPC)]); nc=min(int(c1.numpy()[0]),CAP)
            if nc>0:
                Lc(k_asm,nc,[g,s,cells,mp,u,den,NB,W,US,diag,b,b2,ps,dt,float(PPC),.22])
                for bb,tol,cap in((b,4e-3,300),(b2,.05,40)):
                    rz.zero_(); mxr.zero_(); Lc(k_cg0,nc,[bb,diag,p,r_,d,rz,mxr]); r0=float(mxr.numpy()[0])+1e-9
                    for it in range(cap):
                        dAd.zero_(); Lc(k_cg1,nc,[NB,W,diag,d,Ad,dAd]); rn.zero_(); mxr.zero_(); Lc(k_cg2,nc,[diag,p,r_,d,Ad,rz,dAd,rn,mxr]); Lc(k_cg3,nc,[diag,r_,d,rz,rn]); rz,rn=rn,rz
                        if it%10==9 and float(mxr.numpy()[0])<max(tol*r0,2e-5): break
                    its+=it+1
                    if DB2 and t>DB2 and bb is b: dbg=[it+1,r0,float(mxr.numpy()[0]),nc,float(den.numpy()[cells.numpy()[:nc]].max())/PPC]
                    if bb is b: Lc(k_app,nc,[g,cells,u,NB,W,US,p,ps])
                    else: Lc(k_app2,nc,[g,cells,ud,NB,W,p])
            Lc(k_g2p,n,[g,s,x,v,C,act,u,ud,dt,.995]); vm.zero_(); Lc(k_maxv,n,[x,v,act,vm]); vmax=float(vm.numpy()[0])
            Lc(k_drops,n,[g,x,v,act,den,mul,age,keep,float(PPC),dt,step*3+1,s,E0,pv])
            if DB2 and t>DB2:
                vn_=v.numpy()[:n]; sp_=np.linalg.norm(vn_,axis=1); im=int(sp_.argmax()); hh=hf.numpy(); print('t%.4f dt%.5f KE %.4f p99 %.2f vmax %.2f at %s zmean %.4f cg %s fmax %.4f'%(t,dt,(sp_**2).mean()/2,np.percentile(sp_,99),sp_[im],x.numpy()[im].round(3).tolist(),x.numpy()[:n,2].mean(),['%.3g'%q for q in dbg],hh.max()),flush=True)
            # join the thin layer
            for q in(d3,add,mx,my,imp): q.zero_()
            Lc(f_dep3,n,[s,x,v,mul,d3,imp,pv,dt])
            for _ in range(3): Lc(f_blur,FN,[d3,d3b,0]); Lc(f_blur,FN,[d3b,d3,1])
            Lc(f_join,n,[s,g,x,v,act,den,hf,d3,keep,mul,add,mx,my,imp,pv,dt,step,float(PPC)]); Lc(f_add,FN,[hf,fu,fv,add,mx,my,du,dv]); Lc(f_add2,FN,[fu,fv,du,dv])
            for _ in range(2): Lc(f_blur,FN,[imp,impb,0]); Lc(f_blur,FN,[impb,imp,1])
            kp=keep.numpy()[:n]
            if (kp!=1).any():
                if (kp==-1).any():
                    xb=x.numpy()[:n][kp==-1]; mb=mul.numpy()[:n][kp==-1]
                    for q,mm in zip(xb,mb):      # separate drops: join a neighbour within 2 mm
                        if len(beads):
                            dd=np.hypot(beads[:,0]-q[0],beads[:,1]-q[1]); i=int(dd.argmin())
                            if dd[i]<.0020: V0=beads[i,3]; beads[i,:2]=(beads[i,:2]*V0+q[:2]*pv*mm)/(V0+pv*mm); beads[i,3]=V0+pv*mm; continue
                        beads=np.vstack([beads,[q[0],q[1],s_bed(q),pv*mm]])
                ii=np.nonzero(kp==1)[0]; n2=len(ii); ia=wp.array(ii.astype(np.int32),dtype=int,device=dev)
                if n2:
                    x2=wp.zeros(n2,dtype=vec3,device=dev); v2=wp.zeros(n2,dtype=vec3,device=dev); C2=wp.zeros(n2,dtype=wp.mat33,device=dev); m2=wp.zeros(n2,dtype=float,device=dev); a2=wp.zeros(n2,dtype=float,device=dev); Lc(k_mv1,n2,[ia,mul,m2]); Lc(k_mv1,n2,[ia,age,a2]); mul,age=m2,a2; Lc(k_mv3,n2,[ia,x,x2]); Lc(k_mv3,n2,[ia,v,v2]); Lc(k_mvm,n2,[ia,C,C2]); x,v,C=x2,v2,C2
                n=n2
        else: d3.zero_(); imp.zero_(); vmax=.3
        ns=max(1,int(math.ceil(dt/2.6e-4))); ds=dt/ns
        for _ in range(ns):
            Lc(f_phi,FN,[hf,B,d3,imp,A,Phi,HS,FD]); Lc(f_vel,FN,[hf,B,Phi,fu,fv,gu,gv,HS,FD,ds]); fu,gu=gu,fu; fv,gv=gv,fv; Lc(f_lim,FN,[hf,B,fu,fv,Kl,HS,ds,FD]); Lc(f_upd,FN,[hf,B,fu,fv,Kl,hn,wet,A,Aa,Ar,ds,FD]); hf,hn=hn,hf
        Lc(f_top,FN,[hf,B,s.ft,HS]); t+=dt; step+=1
    print(clip,'FLDONE %.0f s'%(time.time()-T),flush=True)
if __name__=='__main__': main()
