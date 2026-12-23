"""Numbers for the captions, from the parameters each simulation was run with"""
import json
o={}
for v in 'AB':
    Q={k:json.load(open(f'out/{k}_{v}.json'))['P'] for k in('ok','dist','mass','size')}; a=Q['ok']; dx,dy=Q['dist']['gx']-a['gx'],Q['dist']['gy']-a['gy']
    diff={k:sorted(p for p in a if p not in('l0','stop') and Q[k][p]!=a[p]) for k in('dist','mass','size')}
    o[v]={'layout':'wine glass beside a straight path' if v=='A' else 'wine glass in the way, the arm goes around it',
      'exact':{'error':0},
      'distance':{'error_mm':round(((dx*dx+dy*dy)**.5)*1000,1),'what':'the wine glass stands this much closer to the path than in the reconstruction'},
      'mass':{'error_g':round((Q['mass']['mass']-a['mass'])*1000,1),'reconstruction_g':round(a['mass']*1000,1),'real_g':round(Q['mass']['mass']*1000,1),'what':'the filled mug is this much heavier than in the reconstruction'},
      'size':{'error_mm':round((Q['size']['MR']-a['MR'])*2000,1),'reconstruction_mm':round(a['MR']*2000,1),'real_mm':round(Q['size']['MR']*2000,1),'what':'the mug is this much wider than in the reconstruction (whole mug scaled by %.2f)'%Q['size']['sc'],'handle_width_reconstruction_mm':round(a['strap']*1000,1),'handle_width_real_mm':round(Q['size']['strap']*1000,1)},
      'parameters_that_differ_from_exact':diff}
pg={}
for v in 'AB':
    q=o[v]; d,m,w=q['distance']['error_mm'],q['mass'],q['size']; way='past a wine glass' if v=='A' else 'around a wine glass that stands in the way'
    pg[v]={'ok':dict(caption='Precise Reconstruction',aria=f'A robot arm lifts a blue mug of coffee by the handle, carries it {way} and sets it down on a wooden coaster.'),
      'dist':dict(caption=f'Distance off {d:.0f} mm',aria=f'The wine glass stands {d:.0f} mm closer to the path than in the reconstruction. The mug hits the glass, and the glass falls and breaks.'),
      'mass':dict(caption=f'Mass off {m["error_g"]:.0f} g',aria=f'The filled mug weighs {m["real_g"]:.0f} g, not {m["reconstruction_g"]:.0f} g as in the reconstruction. It slips out of the gripper and breaks on the worktop, and the coffee spills.'),
      'size':dict(caption=f'Width off {w["error_mm"]:.0f} mm',aria=f'The mug is {w["real_mm"]:.0f} mm wide, not {w["reconstruction_mm"]:.0f} mm as in the reconstruction, and its handle is wider too. The fingers push against the handle, the mug tips over and the coffee spills.')}
o['page']=pg
json.dump(o,open('captions.json','w'),indent=1); print(json.dumps(o,indent=1))
