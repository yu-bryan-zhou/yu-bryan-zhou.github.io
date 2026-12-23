import numpy as np, json, pp
from scipy.spatial.transform import Rotation as Ro, Slerp
R0,t0,C0=pp.cam(3800)
def look(C,T): C,T=np.array(C,float),np.array(T,float); z=(T-C)/np.linalg.norm(T-C); x=np.cross(z,[0,0,1]); x/=np.linalg.norm(x); return np.stack([x,np.cross(z,x),z])
E=lambda u:u*u*u*(u*(u*6-15)+10); L=lambda a,b,u:np.array(a,float)*(1-u)+np.array(b,float)*u
def sl(A,B,u): return Slerp([0,1],Ro.from_matrix([A,B]))(u).as_matrix()
def arc(p,q,m,u): return (1-u)**2*np.array(p,float)+2*u*(1-u)*np.array(m,float)+u*u*np.array(q,float)
E1=(np.array([.44,-1.84,1.12]),np.array([.635,-.70,.255]),2060.); E1b=(np.array([.56,-1.86,1.14]),np.array([.635,-.70,.255]),2060.)
E2=(np.array([1.18,-2.14,1.52]),np.array([.70,-.79,.24]),2200.); E2b=(np.array([1.52,-1.94,1.56]),np.array([.665,-.74,.24]),2230.)
A=[]
for i in range(156):
    if i<42: u=E(np.clip((i-5)/37,0,1)); C=arc(C0,E1[0],(1.0,-1.55,1.05),u); R=sl(R0,look(*E1[:2]),u); f=1620*(1-u)+E1[2]*u
    elif i<80: u=(i-42)/37; u=u*u*(3-2*u); C=L(E1[0],E1b[0],u); R=look(C,E1[1]); f=E1[2]
    elif i<106: u=E((i-80)/26); C=L(E1b[0],E2[0],u); R=look(C,L(E1[1],E2[1],u)); f=E1[2]*(1-u)+E2[2]*u
    else: u=(i-106)/49; C=L(E2[0],E2b[0],u*u*(3-2*u)*.6+u*.4); R=look(C,E2[1]); f=E2[2]
    A.append([np.asarray(R).ravel().tolist(),C.tolist(),float(f)])
json.dump(A,open('shots/A.json','w'))
# novel views: orbit about the pan and the cooker
def orbit(da,r1,z1,P1,f1,bump=.08,n=78):
    P=np.array([.36,-.47,.10]); d=C0-P; r0=np.hypot(d[0],d[1]); a0=np.arctan2(d[1],d[0]); B=[]
    for i in range(n):
        u=E(np.clip((i-6)/66,0,1)); a=a0+np.radians(da)*u; r=r0*(1-u)+r1*u; z=d[2]*(1-u)+z1*u+bump*np.sin(np.pi*u); T=P*(1-u)+np.array(P1)*u; C=T+np.array([r*np.cos(a),r*np.sin(a),z]); R=look(C,T); w=E(np.clip(i/30,0,1)); R=sl(R0,R,w) if i<30 else R; B.append([np.asarray(R).ravel().tolist(),C.tolist(),float(1620*(1-u)+f1*u)])
    return B
json.dump(orbit(-41,.92,.40,(.37,-.42,.09),1600.),open('shots/B.json','w')); json.dump(orbit(42,.90,.35,(.335,-.45,.10),1540.),open('shots/C.json','w')); print(len(A))
