import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import numpy as np, cv2
def rd(p): return cv2.imread(p,cv2.IMREAD_UNCHANGED)[...,:3][...,::-1].astype(np.float32)
KNEE=.62
def shoulder(x):
    x=np.maximum(x,0); k=KNEE; return np.where(x<k,x,k+(1-k)*(1-np.exp(-(x-k)/(1-k))))
def unshoulder(y):
    k=KNEE; y=np.clip(y,0,.9985); return np.where(y<k,y,k-(1-k)*np.log(1-(y-k)/(1-k)))
def srgb(x): x=np.clip(x,0,1); return np.where(x<=.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def lin(s): return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
C_=.16
def scurve(s): return s+C_*(s-.5)*4*s*(1-s)*.5+0*s
def tone(L,ev=0.,sat=1.):
    """scene-linear RGB -> display RGB 0..1"""
    L=L*2**ev; Y=(L@np.array([.2126,.7152,.0722],np.float32))[...,None]; L=np.maximum(Y+(L-Y)*sat,0); return np.clip(scurve(srgb(shoulder(L))),0,1)
_g=np.linspace(0,1,4097); _t=scurve(srgb(shoulder(_g*4)))
def untone(s): return np.interp(s,_t,_g*4)
def save(p,s): cv2.imwrite(p,(np.clip(s,0,1)[...,::-1]*255+.5).astype(np.uint8))

def rda(p): a=cv2.imread(p,cv2.IMREAD_UNCHANGED).astype(np.float32); return a[...,:3][...,::-1],a[...,3]
def comp(p,ev=.28,bg=(14,15,17)):
    L,A=rda(p); A=np.clip(A,0,1)[...,None]; c=tone(L/np.maximum(A,1e-3),ev); return c*A+np.array(bg)/255*(1-A)
