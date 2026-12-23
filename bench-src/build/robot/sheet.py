"""sheet_A.png, sheet_B.png: one row per clip, six frames each, at page size"""
import sys; from PIL import Image,ImageDraw,ImageFont
FR={'ok_A':[30,46,56,70,92,150],'dist_A':[30,50,56,63,72,150],'mass_A':[30,50,55,58,62,150],'size_A':[14,22,40,50,56,150],'ok_B':[30,48,58,76,100,150],'dist_B':[30,50,55,60,70,150],'mass_B':[30,52,62,66,70,150],'size_B':[14,22,42,54,62,150]}
NM={'ok':'Exact','dist':'Distance','mass':'Mass','size':'Size'}
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for v in sys.argv[1:] or 'AB':
    w,h,g,l=290,218,6,92; im=Image.new('RGB',(l+6*(w+g),4*(h+g+18)),(18,18,20)); d=ImageDraw.Draw(im)
    for r,k in enumerate(('ok','dist','mass','size')):
        y=r*(h+g+18); d.text((8,y+h//2-8),NM[k],fill=(230,230,230),font=f)
        for c,q in enumerate(FR[f'{k}_{v}']): im.paste(Image.open(f'graded/{k}_{v}/{q:04d}.png').convert('RGB').resize((w,h),Image.LANCZOS),(l+c*(w+g),y)); d.text((l+c*(w+g)+4,y+h+1),'%.2f s'%(q/30),fill=(150,150,150),font=f)
    im.save(f'sheet_{v}.png'); print(f'sheet_{v}.png',im.size)
