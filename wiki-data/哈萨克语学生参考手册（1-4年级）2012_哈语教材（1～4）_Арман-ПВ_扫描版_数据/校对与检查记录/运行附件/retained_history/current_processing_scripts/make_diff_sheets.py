import json,sys,textwrap
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path('/workspace/kazakh_reference2012_work');s=Path('/workspace/github-delivery-01/.agents/skills/textbook-ocr/scripts');sys.path.insert(0,str(s))
import review
items=[]
for n in range(1,77):
 if not (p/'round2'/f'{n:03}.json').exists():continue
 raw=json.loads((p/'raw'/f'{n:03}.json').read_text());a=json.loads((p/'round1'/f'{n:03}.json').read_text());b=json.loads((p/'round2'/f'{n:03}.json').read_text())
 for l in raw['lines']:
  aa=a['corrections'].get(l['id'],l['text']);bb=b['corrections'].get(l['id'],l['text'])
  if aa!=bb:items.append(dict(key=f'L{n:03}:{l["id"]}',page=n,bbox=l['bbox'],raw=l['text'],a=aa,b=bb))
(p/'inspection/current_differences.json').write_text(json.dumps(items,ensure_ascii=False,indent=2))
f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for st in range(0,len(items),8):
 c=Image.new('RGB',(1200,8*180),'#eee');d=ImageDraw.Draw(c)
 for j,x in enumerate(items[st:st+8]):
  y=j*180;d.text((5,y),x['key'],font=f,fill='black');im=Image.open(p/'original'/f'{x["page"]:03}.png');a,b,e,g=x['bbox'];crop=im.crop((max(0,a-20),max(0,b-8),min(im.width,e+20),min(im.height,g+8)));crop.thumbnail((1180,76));c.paste(crop,(5,y+23))
  for k,t in enumerate(['a','b']):
   lines=textwrap.wrap(f'{t.upper()}: '+x[t],width=125) or [f'{t.upper()}: [EMPTY]'];d.multiline_text((5,y+103+k*34),'\n'.join(lines),font=f,fill='black',spacing=1)
 c.save(p/'inspection'/f'diffs_{st//8:02}.png')
print('diffs',len(items),'sheets',(len(items)+7)//8)
