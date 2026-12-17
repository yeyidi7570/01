from pathlib import Path
import json
p=Path('/workspace/workbook2019ru4_ocr_work');g={};c={}
def walk(o,n=None,circles=False):
 if isinstance(o,list):
  for x in o:walk(x,n,circles)
 elif isinstance(o,dict):
  n=o.get('page',n)
  if n and 'bbox' in o and not circles:
   b=o['bbox'];assert len(b)==4 and 0<=b[0]<b[2]<=936 and 0<=b[1]<b[3]<=1230
   g.setdefault(str(n),[]).append(b)
  if n and 'center' in o and 'radius' in o and circles:c.setdefault(str(n),[]).append(o['center']+[o['radius']])
  for k,v in o.items():
   if k not in ['bbox','center'] and isinstance(v,(dict,list)):walk(v,n,circles)
for f in sorted((p/'review').glob('graphics_a*.json')):walk(json.loads(f.read_text()))
for f in sorted((p/'review').glob('empty_circles_a*.json')):walk(json.loads(f.read_text()),circles=True)
(p/'review/source_graphics_selected.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n');(p/'review/empty_selector_circles.json').write_text(json.dumps(c,indent=2)+'\n');print({'graphic_regions':sum(map(len,g.values())),'empty_selector_circles':sum(map(len,c.values()))})
