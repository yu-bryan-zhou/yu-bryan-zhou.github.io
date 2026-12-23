"""Frames for the clips: hold the last frame, share frames that are identical by construction, light lens glow and vignette, 960 x 720.  grade.py CLIP OUTDIR"""
import sys,os; import numpy as np; from PIL import Image,ImageFilter; from multiprocessing import Pool
NF=156; W,H=960,720; GAIN=float(os.environ.get('GAIN','.78')); CON=float(os.environ.get('CON','.17'))
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); VG=1-.24*np.clip((((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)/2,0,1)**1.35
def src(c,f):
    """mass is the same as the exact clip until the lift (checked on the simulated poses); clips at rest repeat their last rendered frame"""
    k,v=c.split('_')
    if k=='mass' and f<35: return src('ok_'+v,f)
    d=f'frames/{c}'; n=max(int(q[:4]) for q in os.listdir(d) if q.endswith('.png') and os.path.getsize(f'{d}/{q}')>0); return f'{d}/{min(f,n):04d}.png'
def one(a):
    c,f,o=a; im=Image.open(src(c,f)).convert('RGB').resize((W,H),Image.LANCZOS); x=np.asarray(im,np.float32)/255; lin=x**2.2
    hi=np.clip(lin-.62,0,1); g=np.asarray(Image.fromarray((np.clip(hi*2,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)),np.float32)/510; lin=(lin+.12*g)*VG[...,None]*GAIN; lin=lin*(1+CON*(lin-.18)/(lin+.18))
    y=np.clip(lin,0,1)**(1/2.2); im=Image.fromarray((y*255+.5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.1,42,2)); im.save(f'{o}/{f:04d}.png',compress_level=1)
if __name__=='__main__':
    c,o=sys.argv[1:3]; fs=[int(q) for q in sys.argv[3].split(',')] if len(sys.argv)>3 else range(NF); os.makedirs(o,exist_ok=True)
    with Pool(12) as p: p.map(one,[(c,f,o) for f in fs])
    print(c,'graded',len(list(fs)))
