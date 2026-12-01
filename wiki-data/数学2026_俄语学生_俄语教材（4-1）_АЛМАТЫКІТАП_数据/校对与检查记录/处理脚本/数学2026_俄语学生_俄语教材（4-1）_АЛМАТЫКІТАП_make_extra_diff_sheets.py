from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,math,textwrap
P=Path('/workspace/mathru2026p1_work');out=P/'review/text_differences_extra';out.mkdir(exist_ok=True)
items=json.loads((P/'review/extra_text_differences.json').read_text());font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
for start in range(0,len(items),12):
 part=items[start:start+12];im=Image.new('RGB',(1800,300*math.ceil(len(part)/2)),'#edf1f4');d=ImageDraw.Draw(im)
 for j,z in enumerate(part):
  x=j%2*900;y=j//2*300;b=z['bbox'];src=Image.open(P/'original'/f'{z["page"]:03}.png');crop=src.crop((max(0,int(b[0])-18),max(0,int(b[1])-14),min(src.width,int(b[2])+30),min(src.height,int(b[3])+14)));crop.thumbnail((875,130));im.paste(crop,(x+8,y+25));d.text((x+8,y+3),z['key'],font=font,fill='navy')
  yy=y+163
  for k,c in [('a','#7a241b'),('b','#155b34')]:
   words=textwrap.wrap(z[k].replace('\n',' | '),width=83) or ['∅']
   for ln in words:d.text((x+8,yy),(k.upper()+': ' if ln==words[0] else '   ')+ln,font=font,fill=c);yy+=21
   yy+=5
 im.save(out/f'{start//12:03}.png')
print('text diff sheets',math.ceil(len(items)/12))
