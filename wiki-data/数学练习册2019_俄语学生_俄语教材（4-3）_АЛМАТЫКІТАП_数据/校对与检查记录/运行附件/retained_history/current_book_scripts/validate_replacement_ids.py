from pathlib import Path
import json,sys
sys.path.insert(0,'/workspace/ocr_restore/used_skill/scripts');from review import overlap
p=Path('/workspace/workbook2019ru3_ocr_work');ds=json.loads((p/'adjudication/decisions.completed.v2.json').read_text())['decisions'];issues=[];count=0
for n in range(1,94):
 ls={l['id']:l for l in json.loads((p/'raw'/f'{n:03}.json').read_text())['lines']}
 for r in ds.get(f'R{n:03}:math_regions',{}).get('regions',[]):
  for i in r['source_line_ids']:
   l=ls[i];b=l['bbox'];cov=overlap(b,r['bbox'])/((b[2]-b[0])*(b[3]-b[1]));count+=1
   if cov<.40:issues.append({'page':n,'id':i,'source_bbox_fraction_in_replacement':cov})
assert not issues
x=json.loads((p/'final_v2/065.json').read_text());assert next(l for l in x['lines'] if l['id']=='4')['text']=='1. Реши задачу.'
r={'source_id_geometry_links_checked':count,'suspicious_links':issues,'page65_heading_restored':True,'limitation':'Geometric membership is an anomaly check, not proof of literal correctness. Primary visual inspection remains required.'};(p/'review/replacement_id_validation.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
