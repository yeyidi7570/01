from pathlib import Path
import json,shutil
import numpy as np
from PIL import Image
P=Path('/workspace/digital_literacy_work');p=P/'review/graphics.completed.json';g=json.loads(p.read_text());changes={}
for n in range(1,39):
 a=np.array(Image.open(P/'original'/f'{n:03}.png').convert('RGB'));h,w=a.shape[:2];new=[]
 for l in json.loads((P/'final'/f'{n:03}.json').read_text())['lines']:
  if not l['text'].strip():continue
  x,y,x1,y1=map(int,l['bbox']);q=a[max(0,y):min(h,y1),max(0,x):min(w,x1)].astype(float)
  if not q.size:continue
  cyan=(q[:,:,0]<q[:,:,1]*.7)&(q[:,:,1]>100)&(q[:,:,2]>110);white=q.min(2)>220
  if cyan.mean()>.3 and white.mean()>.03:
   b=[max(0,x-4),max(0,y-4),min(w,x1+4),min(h,y1+4)]
   if not any(max(0,min(b[2],r[2])-max(b[0],r[0]))*max(0,min(b[3],r[3])-max(b[1],r[1]))> .9*(b[2]-b[0])*(b[3]-b[1]) for r in g.get(str(n),[])):new.append(b)
 if new:g.setdefault(str(n),[]).extend(new);changes[str(n)]=new
shutil.copy2(p,p.with_name('graphics.before_badge_repair.json'));p.write_text(json.dumps(g,ensure_ascii=False,indent=2));(P/'review/badge_visual_repair.json').write_text(json.dumps({'reason':'Source white text on saturated cyan badges did not render legibly after foreground color sampling. Preserve only these local source glyph patches; retain searchable Unicode lookup. No OCR text changed.','pages':changes},ensure_ascii=False,indent=2))
print({k:len(v) for k,v in changes.items()})
