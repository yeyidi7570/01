from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,textwrap,sys
P=Path('/workspace/workbook2019ru4_ocr_work');D=Path(sys.argv[1]) if len(sys.argv)>1 else P/'adjudication';items=json.loads((D/'differences.json').read_text())['items'];ls=[(i,x) for i,x in enumerate(items) if x['kind']=='line'];font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
for start in range(0,len(ls),10):
 im=Image.new('RGB',(1900,150*min(10,len(ls)-start)),'white');dr=ImageDraw.Draw(im)
 for row,(i,x) in enumerate(ls[start:start+10]):
  y=row*150;dr.text((4,y+2),f"{i} {x['key']}",font=font,fill='black');src=Image.open(P/'original'/f"{x['page']:03}.png");a,b,c,d=x['bbox'];crop=src.crop((max(0,int(a)-8),max(0,int(b)-8),min(src.width,int(c)+8),min(src.height,int(d)+8)));crop.thumbnail((930,106));im.paste(crop,(5,y+25))
  for j,k in enumerate(['a','b']):
   txt=k.upper()+': '+repr(x[k]);lines=textwrap.wrap(txt,100) or ['']
   dr.multiline_text((950,y+4+j*69),'\n'.join(lines[:4]),font=font,fill=('navy' if j==0 else 'darkred'))
  dr.line((0,y+149,1900,y+149),fill='gray')
 im.save(D/f'line_sheet_{start//10:02}.png')
summary=[]
for i,x in enumerate(items):
 if x['kind']!='line':
  summary.append({'index':i,'key':x['key'],'a':[{k:z[k] for k in ['bbox','text','transcription','source_line_ids'] if k in z} for z in x['a']],'b':[{k:z[k] for k in ['bbox','text','transcription','source_line_ids'] if k in z} for z in x['b']]})
(D/'region_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print('SHEETS',len(list(D.glob('line_sheet*'))))
