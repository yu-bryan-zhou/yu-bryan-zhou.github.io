import seg,cv2,numpy as np,os,sys
from concurrent.futures import ProcessPoolExecutor
O='out/tiles/'; os.makedirs(O,exist_ok=True)
def one(j): n=seg.SEG[j]; im=(np.clip(seg.tile(n),0,1)*255+.5).astype(np.uint8)[...,::-1]; cv2.imwrite(O+f'mt-{j:02d}.png',im); return j
if __name__=='__main__':
    J=[int(a) for a in sys.argv[1:]] or list(range(1,17))
    with ProcessPoolExecutor(8) as e: list(e.map(one,J))
    r=[cv2.imread(O+f'mt-{j:02d}.png') for j in range(1,17)]; g=12; row=lambda k,s:np.hstack([np.pad(cv2.resize(q,s,interpolation=cv2.INTER_AREA),((g//2,g//2),(g//2,g//2),(0,0)),constant_values=18) for q in k]); cv2.imwrite('out/tiles.png',np.vstack([row(r[i:i+4],(420,280)) for i in range(0,16,4)])); cv2.imwrite('out/tiles_small.png',np.vstack([row(r[i:i+4],(142,96)) for i in range(0,16,4)]))
