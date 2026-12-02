import sys
from PIL import Image, ImageDraw, ImageFont
out=sys.argv[1]
shapes=[(1600,1200),(1920,1080),(900,1600),(3000,1000),(1280,960),(1080,1920),(1920,1080),(1200,1200),(1600,1200),(2400,1080),(1280,960),(1920,1080)]
try: F=ImageFont.truetype('DejaVuSans-Bold.ttf',60)
except Exception: F=ImageFont.load_default()
for i,(w,h) in enumerate(shapes):
    im=Image.new('RGB',(w,h),(30+i*14,70,110));d=ImageDraw.Draw(im)
    d.rectangle([4,4,w-5,h-5],outline=(255,210,0),width=14)
    for (x,y,t) in ((20,20,'TL'),(w-140,20,'TR'),(20,h-90,'GEO 24 Nov'),(w-180,h-90,'BR')):
        d.text((x,y),t,fill=(255,255,255),font=F)
    im.save(f'{out}/c{i}.jpg',quality=85)
print('ok')
