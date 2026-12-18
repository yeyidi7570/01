from pathlib import Path
import json
p=Path('/workspace/speech2018_ocr_work');s=p/'used_skill/scripts/rebuild_engine.py';t=s.read_text();needle=' for cx,cy,rr in circles:page.draw_circle'
assert 'manual_source_vectors' not in t
idx=t.index(needle)
t=t[:idx]+''' # Source-viewed faint rules and rounded text frames; no new answer content.
 for v in CFG.get('manual_source_vectors',{}).get(str(n),[]):
  if v['kind']=='line':page.draw_line(v['bbox'][:2],v['bbox'][2:],color=(.57,.57,.57),width=1.0)
  elif v['kind']=='rounded_rect':page.draw_rect(fitz.Rect(v['bbox']),color=(.60,.60,.60),width=1.0,radius=.12)
  grid_vectors+=1
'''+t[idx:];s.write_text(t)
c=json.loads((p/'render_config_v3.json').read_text());v={}
def line(n,b):v.setdefault(str(n),[]).append({'kind':'line','bbox':b})
def box(n,b):v.setdefault(str(n),[]).append({'kind':'rounded_rect','bbox':b})
for y,y1 in [(464,552),(564,686),(703,790),(807,934),(950,1037),(1052,1176)]:box(53,[125,y,1028,y1])
box(54,[92,112,999,197]);box(54,[92,212,999,365])
for n,x,x1,ys in [(16,140,1045,[1494]),(32,145,1020,[1477]),(37,81,1018,[152,710,1106]),(38,133,1020,[138,706]),(49,150,1024,[1417,1457]),(60,94,1000,[192,250,895]),(75,125,1030,[1228,1274,1321,1367,1414,1461])]:
 for y in ys:line(n,[x,y,x1,y])
c['manual_source_vectors']=v
c.setdefault('exact_text_crops',{}).setdefault('4',[]).append([180,416,1055,461])
(p/'render_config_v4.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
print('Source-reviewed vector repairs',sum(map(len,v.values())))
