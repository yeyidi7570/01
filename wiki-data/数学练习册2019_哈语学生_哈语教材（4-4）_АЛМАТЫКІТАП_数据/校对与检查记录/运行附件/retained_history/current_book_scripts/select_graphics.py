from pathlib import Path
import json
p=Path('/workspace/workbook2019p4_ocr_work');g={}
def walk(o,n=None):
 if isinstance(o,list):
  for x in o:walk(x,n)
 elif isinstance(o,dict):
  n=o.get('page',n)
  if n and 'bbox' in o:g.setdefault(str(n),[]).append(o['bbox'])
  for k,v in o.items():
   if k!='bbox' and isinstance(v,(list,dict)):walk(v,n)
for f in sorted((p/'review').glob('graphics_a*.json')):walk(json.loads(f.read_text()))
# Direct primary observations: source form blanks, operation-order superscripts,
# cursive printed labels and original sequence blanks must retain geometry.
forms={10:[[30,570,905,625],[30,804,905,862]],31:[[60,230,450,295],[60,690,475,760]],53:[[73,635,460,695],[73,780,470,835],[73,925,475,985]],60:[[470,160,880,405]],72:[[85,340,875,470]],78:[[90,575,870,625]],79:[[90,350,810,500]]}
for n,boxes in forms.items():g.setdefault(str(n),[]).extend(boxes)
# Primary observed multi-line green titles; preserve the exact localized title geometry.
import sys
sys.path.append('/workspace/workbook2019_paddle_env/lib/python3.12/site-packages')
import numpy as np
from PIL import Image
for n in [14,23,25,26,32,34,39,41]:
 z=np.array(Image.open(p/'original'/f'{n:03}.png').convert('RGB')).astype('int16')
 mask=(z[:,:,1]-z[:,:,0]>12)&(z[:,:,1]-z[:,:,2]>20)&(z[:,:,0]>90)
 rows=np.where((mask.sum(axis=1)>300)&(np.arange(len(z))>50)&(np.arange(len(z))<250))[0]
 assert len(rows)
 ys0,ys1=int(rows.min()),int(rows.max()+1);xs=np.where(mask[ys0:ys1].sum(axis=0)>3)[0]
 g.setdefault(str(n),[]).append([int(xs.min()),ys0,int(xs.max()+1),ys1])
(p/'review/source_graphics_selected.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
(p/'review/source_forms_selected.json').write_text(json.dumps(forms,ensure_ascii=False,indent=2)+'\n')
(p/'review/empty_selector_circles.json').write_text('{}\n')
print('Selected regions',sum(map(len,g.values())))
