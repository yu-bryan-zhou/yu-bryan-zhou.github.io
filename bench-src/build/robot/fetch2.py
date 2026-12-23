import json,os,io,zipfile,urllib.request as U
from concurrent.futures import ThreadPoolExecutor as T
def get(u,t=55): return U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=t).read()
def acg(k):
    d=f'assets/{k}'; os.makedirs(d,exist_ok=True)
    if len(os.listdir(d))>2: return k
    z=zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={k}_4K-JPG.zip',300)))
    for n in z.namelist():
        b=os.path.basename(n)
        if b.endswith('.jpg') and not b.startswith('.'): open(f'{d}/{b}','wb').write(z.read(n))
    return k,sorted(os.listdir(d))
def save(a):
    u,p=a; os.makedirs(os.path.dirname(p),exist_ok=True)
    if not os.path.exists(p): b=get(u,300); open(p,'wb').write(b)
    return p
def m(k): f=json.loads(get('https://api.polyhaven.com/files/'+k))['gltf']; f=f.get('2k',list(f.values())[0])['gltf']; return [(f['url'],f'assets/{k}/{k}.gltf')]+[(v['url'],f'assets/{k}/{n}') for n,v in f['include'].items()]
def x(k): f=json.loads(get('https://api.polyhaven.com/files/'+k)); return [(f[q]['4k']['jpg']['url'],f'assets/{k}/{q}.jpg') for q in('Diffuse','Rough','nor_gl')]
with T(10) as t:
    A=[t.submit(acg,k) for k in('Marble012','Marble019','Onyx015')]; jobs=[]
    for r in t.map(m,'brass_pot_02 brass_pan_01 ceramic_vase_04'.split()): jobs+=r
    for r in t.map(x,['smoked_walnut_veneer','black_walnut_veneer_01']): jobs+=r
    print(len(list(t.map(save,jobs)))); [print(a.result()) for a in A]
