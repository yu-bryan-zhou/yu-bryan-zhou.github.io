"""Render the skill clip: clip.py OUT.mp4 [crf] [segments...]; frames go to out/frames/<segment>/"""
import os,sys,subprocess,numpy as np,cv2; os.environ.setdefault('OMP_NUM_THREADS','2'); cv2.setNumThreads(2)
from concurrent.futures import ProcessPoolExecutor
import seg
FF='/local1/bryanzhou008/3d/tools/ytdlp-venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2'; O='out/frames/'
LEN=lambda n:seg.NIN if n=='input' else seg.N
def part(a):
    n,i0,i1=a; d=O+n+'/'; os.makedirs(d,exist_ok=True); j=seg.SEG.index(n); prev=None
    for i in range(i0,i1):
        im=getattr(seg,'s_'+n)(i)
        if i<5 and j>0:
            if prev is None: p=seg.SEG[j-1]; seg.NONAME=True; prev=getattr(seg,'s_'+p)(LEN(p)-1); seg.NONAME=False
            u=(i+1)/6; im=prev*(1-u)+im*u
        cv2.imwrite(d+f'{i:03d}.png',(np.clip(im,0,1)*255+.5).astype(np.uint8)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
    return a
if __name__=='__main__':
    out=sys.argv[1]; crf=sys.argv[2] if len(sys.argv)>2 else '23'; which=sys.argv[3:] or seg.SEG
    if which!=['none']:
        J=[(n,i,min(i+13,LEN(n))) for n in which for i in range(0,LEN(n),13)]
        with ProcessPoolExecutor(36) as e:
            for a in e.map(part,J): pass
    p=subprocess.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','810x1440','-r','30','-i','-','-c:v','libx264','-preset','slow','-crf',crf,'-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-vf','scale=out_color_matrix=bt709','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for n in seg.SEG:
        for i in range(LEN(n)): p.stdin.write(cv2.imread(O+n+f'/{i:03d}.png').tobytes())
    p.stdin.close(); p.wait(); print('CLIP',os.path.getsize(out))
