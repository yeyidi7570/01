from pathlib import Path
import json,sys
sys.path.insert(0,'/workspace/ocr_restore/used_skill/scripts');from review import overlap
p=Path('/workspace/workbook2019ru4_ocr_work');bad=[];count=0
for n in range(1,86):
 d=json.loads((p/'final_v2'/f'{n:03}.json').read_text());raw={z['id']:z for z in json.loads((p/'raw'/f'{n:03}.json').read_text())['lines']}
 for l in d['lines']:
  for i in l.get('source_line_ids',[]):
   b=raw[i]['bbox'];ratio=overlap(l['bbox'],b)/((b[2]-b[0])*(b[3]-b[1]));count+=1
   if ratio<.5:bad.append(dict(page=n,region=l['id'],source_id=i,text=raw[i]['text'],ratio=ratio,source_bbox=b,region_bbox=l['bbox']))
r={'source_id_associations':count,'low_overlap_associations':bad,'criterion':'At least half original text bbox lies in replacement region; flags need direct source adjudication, never automatic deletion.'}
(p/'review/review_geometry_validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
