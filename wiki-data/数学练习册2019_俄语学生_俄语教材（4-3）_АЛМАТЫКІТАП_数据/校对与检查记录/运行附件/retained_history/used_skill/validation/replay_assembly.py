"""Recorded compatibility test, NOT an independent proofreading implementation.
Run only after actually inspecting the three scans. Reuses retained final as test
oracle to exercise serialization; never use it to fake two independent rounds.
"""
import sys,json,subprocess,argparse
from pathlib import Path
skill=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(skill/'scripts'))
from ocr import read,put
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-root',required=True);parser.add_argument('--scans-inspected',action='store_true');args=parser.parse_args()
if not args.scans_inspected:parser.error('Inspect original pages first; do not claim an unperformed visual review')
root=Path(args.run_root).resolve();work=root/'replay'
d=read(root/'compare/decisions.template.json')
d.update(reviewer='root Agent; retained-final compatibility replay, not new proofreading approval',visual_review_pages=[6,18,119])
for n in [6,18,119]:
 raw=read(work/'raw'/f'{n:03}.json');final=read(work/'final'/f'{n:03}.json');byid={l['id']:l for l in final['lines']}
 for l in raw['lines']:
  key=f'L{n:03}:{l["id"]}';f=byid[l['id']]
  decision=dict(text=f['text'],reason='Compatibility replay from retained final; no new textual or human approval')
  if l['bbox']!=f['bbox']:decision['bbox']=f['bbox']
  if key in d['decisions']:d['decisions'][key]=decision
  elif f['text']!=l['text']:d['extra_line_corrections'][key]=decision
 for field,prefix in [('math_regions','math_'),('additions','add_')]:
  key=f'R{n:03}:{field}'
  if key not in d['decisions']:continue
  regions=[dict(bbox=l['bbox'],text=l['text'],source_line_ids=l.get('source_line_ids',[]),reason='Retained-final compatibility replay') for l in final['lines'] if l['id'].startswith(prefix)]
  d['decisions'][key]=dict(regions=regions,reason='Retained-final compatibility replay; no new segmentation or OCR')
put(root/'compare/decisions.replay.json',d)
subprocess.run([sys.executable,str(skill/'scripts/review.py'),'assemble','--work',str(work),'--decisions',str(root/'compare/decisions.replay.json'),'--output',str(root/'candidate_final')],check=True)
checks=[]
for n in [6,18,119]:
 a=read(work/'final'/f'{n:03}.json');b=read(root/'candidate_final'/f'{n:03}.json')
 aa=[(l['id'],l['text'],l['bbox']) for l in a['lines']];bb=[(l['id'],l['text'],l['bbox']) for l in b['lines']]
 assert aa==bb,(n,[(x,y) for x,y in zip(aa,bb) if x!=y])
 checks.append(dict(pdf_page=n,line_records=len(aa),id_text_bbox_equal_to_retained_final=True))
put(root/'assemble_replay_check.json',dict(mode='compatibility replay; main Agent viewed full scans, not a fresh proofreading round',pages=checks))
