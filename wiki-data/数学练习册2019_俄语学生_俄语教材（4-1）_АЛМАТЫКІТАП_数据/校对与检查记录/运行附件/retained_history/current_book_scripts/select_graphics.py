from pathlib import Path
import json,sys
sys.path.append('/workspace/workbook2019_paddle_env/lib/python3.12/site-packages')
import numpy as np
from PIL import Image
p=Path('/workspace/workbook2019ru1_ocr_work');g={}
def walk(o,n=None):
 if isinstance(o,list):
  for x in o:walk(x,n)
 elif isinstance(o,dict):
  n=o.get('page',n)
  if n and 'bbox' in o:g.setdefault(str(n),[]).append(o['bbox'])
  for k,v in o.items():
   if k!='bbox' and isinstance(v,(dict,list)):walk(v,n)
for f in sorted((p/'review').glob('graphics_a*.json')):walk(json.loads(f.read_text()))
# Source fill-in form: preserve the original answer-blank geometry.
g.setdefault('6',[]).append([45,105,830,291])
# Original multi-line title geometry directly observed by the primary agent.
for n in [18,22,25,40,42,65,74]:
 z=np.array(Image.open(p/'original'/f'{n:03}.png').convert('RGB')).astype('int16');mask=(z[:,:,1]-z[:,:,0]>12)&(z[:,:,1]-z[:,:,2]>20)&(z[:,:,0]>90)
 rows=np.where((mask.sum(axis=1)>300)&(np.arange(len(z))>50)&(np.arange(len(z))<300))[0];assert len(rows)
 y0,y1=int(rows.min()),int(rows.max()+1);xs=np.where(mask[y0:y1].sum(axis=0)>3)[0];g.setdefault(str(n),[]).append([int(xs.min()),y0,int(xs.max()+1),y1])
(p/'review/source_graphics_selected.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
(p/'review/empty_selector_circles.json').write_text(json.dumps({'7': [[141, 378, 15], [326, 378, 15], [543, 379, 15], [759, 379, 15]], '72': [[129, 582, 25], [297, 582, 25], [464, 582, 25], [664, 580, 25]]},indent=2)+'\n')
print('Selected local source graphics:',sum(map(len,g.values())))
