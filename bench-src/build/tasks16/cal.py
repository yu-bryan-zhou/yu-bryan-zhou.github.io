# measure each material against the film and update its albedo gain:  cal.py render.exr ids.exr ids.json
import grade as G, sys, json, os, numpy as np, cv2
R=G.rd(sys.argv[1]); I=G.rd(sys.argv[2]); T=json.load(open(sys.argv[3])); H,W=R.shape[:2]; I=cv2.resize(I,(W,H),interpolation=cv2.INTER_NEAREST); d=np.round((I-.02)*8).astype(int); code=d[...,0]+8*d[...,1]+64*d[...,2]
f=cv2.resize(cv2.imread('full/03800.jpg'),(W,H),interpolation=cv2.INTER_AREA)[...,::-1].astype(np.float32)/255; EV=float(sys.argv[4]) if len(sys.argv)>4 else 0.; F=G.untone(f)/2**EV; ok=(f.max(2)<.97)
P='gains.json'; g=json.load(open(P)) if os.path.exists(P) else {}; SK=('glass','clear','flame','hidden','slot','cooksteel','lidrim','rimsteel','spoutm','knobside','knobtop','hole','core','oilcore','panelsteel','t_','lidglass')
OK={'tile','quartz','griddle','griddleside','iron','eggm','creamcoat','creamin','cookblack','cookpanel','beechpan','beechsaucepan','beechknob','panelglass','lidlabel','plate','l_bbq','l_soy','l_red','l_teal','l_olive','l_s0','l_s3','l_mill','l_pep','l_salt','l_tag','peppertin'}
for k,c in sorted(T.items(),key=lambda x:x[1]):
    m=cv2.erode((code==c).astype(np.uint8),np.ones((3,3)))>0; m&=ok; n=int(m.sum())
    if n<140 or k not in OK: continue
    a=np.array([np.mean(np.sort(F[m][:,i])[n//8:-n//8]) for i in range(3)]); b=np.array([np.mean(np.sort(R[m][:,i])[n//8:-n//8]) for i in range(3)]); r=np.clip(a/np.maximum(b,1e-4),.45,2.2)**.75; o=np.array(g.get(k,[1,1,1])); q=np.clip(o*r,.3,3.2); g[k]=[round(float(v),4) for v in q]; print(f'{k:12s} n {n:6d} ratio',(a/b).round(2),'gain',q.round(2))
json.dump(g,open(P,'w'),indent=1)
