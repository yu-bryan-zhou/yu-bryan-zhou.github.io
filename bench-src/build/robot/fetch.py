import json,os,urllib.request as U,sys
from concurrent.futures import ThreadPoolExecutor as T
def get(u): return U.urlopen(U.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=50).read()
j=json.loads(get('https://ambientcg.com/api/v2/full_json?q=marble&type=Material&limit=60&include=imageData,downloadData'))
json.dump(j,open('assets/th/acg.json','w')); A=j['foundAssets']; print(len(A),[a['assetId'] for a in A])
def one(a):
    try:
        u=a['previewImage'].get('256-JPG-FFFFFF') or list(a['previewImage'].values())[0]; open(f"assets/th/{a['assetId']}.jpg",'wb').write(get(u)); return 1
    except Exception as e: return str(e)[:80]
with T(12) as t: print([r for r in t.map(one,A)])
for k in ('marble_01','black_walnut_veneer_01','smoked_walnut_veneer','american_walnut_veneer','long_white_tiles'):
    try: open(f'assets/th/ph_{k}.png','wb').write(get(f'https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?height=256'))
    except Exception as e: print(k,str(e)[:80])
for k in ('pot_enamel_01','brass_pan_01','brass_pot_02','ceramic_pot','ceramic_vase_04','ceramic_vase_03','wooden_bowl_01','brass_vase_03','tea_set_01','vintage_electric_kettle','wicker_basket_01'):
    try: open(f'assets/th/m_{k}.png','wb').write(get(f'https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?height=256'))
    except Exception as e: print(k,str(e)[:80])
