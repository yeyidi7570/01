from pathlib import Path
import json,math,textwrap
from PIL import Image,ImageDraw,ImageFont
P=Path('/workspace/digital_literacy_work');out=P/'review/diff_sheets_extra';out.mkdir(exist_ok=True)
items=[];skipped=[]
def overlap(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
for f in sorted((P/'round2').glob('*.json')):
 n=int(f.stem);a=json.loads((P/'round1'/f.name).read_text());b=json.loads(f.read_text());raw=json.loads((P/'raw'/f.name).read_text())
 for l in raw['lines']:
  aa=a['corrections'].get(l['id'],l['text']);bb=b['corrections'].get(l['id'],l['text'])
  if aa==bb:continue
  d=dict(key=f'L{n:03}:{l["id"]}',page=n,bbox=l['bbox'],raw=l['text'],a=aa,b=bb)
  if not aa or not bb:
   r=a if not aa else b;regions=r.get('additions',[])+r.get('math_regions',[])+r.get('graphic_regions',[]);box=l['bbox'];area=max(1,(box[2]-box[0])*(box[3]-box[1]))
   if any(overlap(box,z['bbox'])>.5*area for z in regions):skipped.append(d);continue
  items.append(d)
(P/'review/visual_differences_all.json').write_text(json.dumps({'items':items,'region_linked_empty_differences':skipped},ensure_ascii=False,indent=2))
oldkeys={x['key'] for x in json.loads((P/'review/visual_differences_partial.json').read_text())['items']}
items=[x for x in items if x['key'] not in oldkeys]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21)
for start in range(0,len(items),12):
 group=items[start:start+12];s=Image.new('RGB',(1800,190*len(group)),'#f5f5f5');draw=ImageDraw.Draw(s)
 for i,d in enumerate(group):
  y=i*190;draw.line((0,y,1800,y),fill='#aaaaaa');draw.text((6,y+4),d['key'],font=font,fill='black');b=d['bbox'];im=Image.open(P/'original'/f'{d["page"]:03}.png');crop=im.crop((max(0,int(b[0])-15),max(0,int(b[1])-10),min(im.width,int(b[2])+15),min(im.height,int(b[3])+10)));scale=min(2.5,730/crop.width,140/crop.height);crop=crop.resize((max(1,int(crop.width*scale)),max(1,int(crop.height*scale))));s.paste(crop,(5,y+35))
  for j,k in enumerate(['a','b']):
   txt=k.upper()+': '+repr(d[k]);txt+=' ['+' '.join(f'U+{ord(c):04X}' for c in d[k] if c.isascii() and c.isalpha())+']' if any(c.isascii() and c.isalpha() for c in d[k]) else ''
   lines=textwrap.wrap(txt,width=78) or [''];draw.multiline_text((770,y+8+j*85),'\n'.join(lines),font=font,fill='#004488' if k=='a' else '#882200',spacing=2)
 s.save(out/f'{start//12:03}.png')
print('page reviews',len(list((P/'round2').glob('*.json'))),'differences to visually adjudicate',len(items),'region-linked empties',len(skipped),'sheets',math.ceil(len(items)/12))
