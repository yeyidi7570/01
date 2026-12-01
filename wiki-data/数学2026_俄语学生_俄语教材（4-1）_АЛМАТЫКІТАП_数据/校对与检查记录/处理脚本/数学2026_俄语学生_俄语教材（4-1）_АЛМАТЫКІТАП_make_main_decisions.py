"""Serialize root Agent's source-reviewed decisions, not a proofreading engine.
Source overview all172, text/extra diff contact sheets, and regional A/B inspection
were performed by the root Agent. All choices are made explicit before assembly.
"""
import json,copy,re
from pathlib import Path
P=Path('/workspace/mathru2026p1_work');load=lambda p:json.loads(p.read_text());items=load(P/'main_review/differences.json');ovr=load(P/'review/root_overrides.json')
# Explicit preferences established during root's regional source comparison.
prefer_a={7,38,39,61,92,96,101,106,128,130,138}
def area(b):return max(1,(b[2]-b[0])*(b[3]-b[1]))
def overlap(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def norm(t):return re.sub(r'\s+','',t).replace('–','−').replace('—','−')
def cleanup(n,z,round_no):
 z=copy.deepcopy(z);t=z['transcription']
 if n==7:t=t.replace(' (16 санының үстінде)','')
 if n==8:t=t.replace('[Таразының сол табағы] ','').replace('[оң табағы] ','')
 if n==26 and round_no==1:t='1 мм²   1 см²   1 дм²   1 м²   1 а   1 га\n· 100   · 100   · 100   · 100   · 100'
 if n==128 and round_no==2 and t.startswith('Часы:'):t='12 1 2 3 4 5 6 7 8 9 10 11'
 if n==170:t=re.sub('_+',' ',t)
 z['transcription']=t;return z
out=dict(input_fingerprint=items['input_fingerprint'],reviewer_type='AI',reviewer='root Agent; source page overviews and source-crop comparison',visual_review_pages=list(range(1,173)),decisions={},extra_line_corrections={},unresolved_by_page={},notes=[
 'Two independent AI rounds; no human/teacher approval asserted.',
 'All original source pages retained. Numbered lines and inactive raw IDs remain traceable.',
 'Regional transcriptions are literal lookup text; 2D math/cell layout remains authoritative in localized source images.',
 'No inferred clock-hand times, descriptions, solutions or filled answers are included in body transcriptions.'
])
for d in items['items']:
 if d['kind']=='line':
  k=d['key'];side=ovr['choices'].get(k,'b');text=ovr['custom'].get(k,d[side]);out['decisions'][k]=dict(text=text,reason=ovr.get('reasons',{}).get(k,'Source crop checked; preserve the independently positioned text/mark rather than append a neighbouring glyph into a small OCR box.'),selected_round=side)
for n in range(1,173):
 raw=load(P/'raw'/f'{n:03}.json');a=load(P/'round1'/f'{n:03}.json');b=load(P/'round2'/f'{n:03}.json')
 primary,secondary=(a,b) if n in prefer_a else (b,a);pr,sr=(1,2) if n in prefer_a else (2,1)
 regions=[(cleanup(n,z,pr),pr) for z in primary['math_regions']]
 # Add spatially distinct source content omitted from one region list. Contained
 # duplicates are rejected; partial overlaps are explicitly reported for review.
 for z in secondary['math_regions']:
  z=cleanup(n,z,sr)
  if any(overlap(z['bbox'],x['bbox'])>.30*min(area(z['bbox']),area(x['bbox'])) for x,_ in regions):continue
  regions.append((z,sr))
 regions=sorted(regions,key=lambda z:(z[0]['bbox'][1],z[0]['bbox'][0]))
 key=f'R{n:03}:math_regions'
 if key in {d['key'] for d in items['items']}:
  rr=[]
  for z,rd in regions:
   box=z['bbox'];ids=[l['id'] for l in raw['lines'] if overlap(l['bbox'],box)>.55*area(l['bbox'])]
   rr.append(dict(bbox=box,text=z['transcription'],source_line_ids=ids,reason='Source regional content checked; literal transcription only, original localized artwork remains authoritative.',selected_round=rd))
  out['decisions'][key]=dict(regions=rr,reason='Root source comparison: preserve complete regions, reject contained duplicates and remove non-printed interpretive descriptions.')
 additions=[]
 for z in b['additions']:
  box=z['bbox'];t=z['text']
  if any(overlap(box,x['bbox'])>.7*area(box) for x,_ in regions):continue
  if any(l['text'] and norm(t)==norm(b['corrections'].get(l['id'],l['text'])) and overlap(box,l['bbox'])>.3*min(area(box),area(l['bbox'])) for l in raw['lines']):continue
  additions.append(dict(bbox=box,text=t,reason=z.get('reason','Source omission restored'),source_line_ids=[]))
 key=f'R{n:03}:additions'
 if key in {d['key'] for d in items['items']}:out['decisions'][key]=dict(regions=additions,reason='Source checked: restore actual omissions, keep neighbouring punctuation in its own bbox, reject math-contained and same-text overlapping duplicates.')
# Explicitly retain structural limitations rather than descriptive text as body.
for n in [18,39,92,108]:out['unresolved_by_page'].setdefault(str(n),[]).append({'reason':'Tiny carry/borrow and cancellation positions are preserved visually; plain Unicode transcription does not fully encode 2D placement.','status':'visual_source_authoritative'})
out['unresolved_by_page'].setdefault('54',[]).append({'reason':'Tiny decorative caption punctuation is uncertain; original artwork retained without inventing a comma.','bbox':[1100,90,1380,330]})
(P/'main_review/decisions.completed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('Explicit decisions',len(out['decisions']),'regions',sum(len(d.get('regions',[])) for d in out['decisions'].values()))
