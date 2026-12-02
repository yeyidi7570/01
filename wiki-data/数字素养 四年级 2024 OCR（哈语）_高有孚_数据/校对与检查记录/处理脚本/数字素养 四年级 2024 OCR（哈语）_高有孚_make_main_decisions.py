"""Serialize the root's source-reviewed choices; both independent reviews remain immutable."""
from pathlib import Path
import json,copy
P=Path('/workspace/digital_literacy_work')
read=lambda p:json.loads(p.read_text())
def overlap(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def area(b):return max(1,(b[2]-b[0])*(b[3]-b[1]))
config=read(P/'review/root_choices.json');out=read(P/'main_review/decisions.template.json')
out.update(reviewer='Codex root: direct source-page overviews and source difference crops',reviewer_type='AI',visual_review_pages=list(range(1,39)))
all_diffs=read(P/'main_review/differences.json')['items'];selected={};graphics={};rejected=[]
for n in range(1,39):
 raw=read(P/'raw'/f'{n:03}.json');a=read(P/'round1'/f'{n:03}.json');b=read(P/'round2'/f'{n:03}.json')
 current={l['id']:a['corrections'].get(l['id'],l['text']) for l in raw['lines']}
 for l in raw['lines']:
  key=f'L{n:03}:{l["id"]}';pick=config['line_overrides'].get(key,'a');r=a if pick=='a' else b;t=r['corrections'].get(l['id'],l['text'])
  t=config.get('custom_text',{}).get(key,t);current[l['id']]=t
  if key in out['decisions']:out['decisions'][key]=dict(text=t,reason='Root source comparison: retain literal text and its own word-level geometry; use recorded crop override when required.',selected_round=pick)
 adds=copy.deepcopy(a.get('additions',[]));maths=copy.deepcopy(a.get('math_regions',[]))
 if n==17:
  # The source is a 9-row letter grid. The independent row transcription is complete.
  grid=[300,6352,1548,6992];adds=[z for z in adds if overlap(z['bbox'],grid)<.5*area(z['bbox'])]+copy.deepcopy(b['additions'])
 for field,regions in [('additions',adds),('math_regions',maths)]:
  for z in b.get(field,[]):
   if n==17 and field=='additions':continue
   if any(overlap(z['bbox'],v['bbox'])>.4*min(area(z['bbox']),area(v['bbox'])) for v in adds+maths):continue
   # A second transcription must not duplicate correctly retained OCR in a screenshot.
   if any(current[l['id']] and overlap(z['bbox'],l['bbox'])>.55*area(l['bbox']) for l in raw['lines']):
    rejected.append(dict(page=n,field=field,proposal=z,reason='Existing word-level text retained; do not duplicate or squeeze a whole screenshot transcription into its word box.'));continue
   regions.append(copy.deepcopy(z))
 # Graphic operands are images, not words printed in the source. Do not invent animal/shape labels.
 if n==7:
  for z in maths:z['transcription']='+ + = 30\n+ + = 18\n− = 2\n+ · = ?\nЖауабы:';z['reason']='Only printed operators/numbers are transcribed; animal operands remain in the source image, no answers inferred.'
 if n==11:
  maths[0]['transcription']='+ + = 90\n+ + = 60\n− − = 7\n+ − =';maths[1]['transcription']='+ = 10\n+ = 14\n− = 6\n+ = 14\n='
  for z in maths:z['reason']='Partial literal transcription only; graphic animal operands and blank answer fields are preserved as source artwork.'
 if n==24:
  maths[0]['transcription']='+ = 10\n· + = 12\n· − · =\n= ?';maths[0]['reason']='Only printed operators/numbers; oval/square/triangle operands remain in original image. Shape names are not source text.'
 for field,regions in [('math_regions',maths),('additions',adds)]:
  key=f'R{n:03}:{field}'
  if key not in out['decisions']:continue
  chosen=[]
  for z in regions:
   text=z.get('text',z.get('transcription',''));ids=[l['id'] for l in raw['lines'] if overlap(l['bbox'],z['bbox'])>.55*area(l['bbox'])]
   chosen.append(dict(bbox=z['bbox'],text=text,reason=z.get('reason','Source-reviewed missing text'),source_line_ids=ids))
   # Both additions and formula regions explicitly replace covered fragments.
   for rid in ids:
    k=f'L{n:03}:{rid}';decision=dict(text='',reason='Root explicitly replaces this fragment with the source-reviewed region transcription; raw ID/text remain retained.')
    if k in out['decisions']:out['decisions'][k]=decision
    else:out['extra_line_corrections'][k]=decision
  out['decisions'][key]=dict(regions=chosen,reason='Root compared both proposals with all source-page tile overviews; retain nonduplicated literal regions and no inferred answers.')
  selected[f'{n:03}:{field}']=chosen
 graphics[str(n)]=[z['bbox'] for z in a.get('graphic_regions',[])]
 for z in b.get('graphic_regions',[]):
  if not any(overlap(z['bbox'],v)>.45*min(area(z['bbox']),area(v)) for v in graphics[str(n)]):graphics[str(n)].append(z['bbox'])
 # Avoid a detached bullet and a duplicated prefix on the same source text row.
 bullets=[l for l in raw['lines'] if current[l['id']].strip()=='•']
 for l in raw['lines']:
  t=current[l['id']];box=l['bbox'];cy=(box[1]+box[3])/2
  if t.lstrip().startswith('•') and t.strip()!='•' and any(z['bbox'][2]<=box[0]+5 and 0<=box[0]-z['bbox'][2]<100 and abs((z['bbox'][1]+z['bbox'][3])/2-cy)<(box[3]-box[1])*.5 for z in bullets):
   k=f'L{n:03}:{l["id"]}';decision=dict(text=t.lstrip()[1:].lstrip(),reason='Source bullet already retained as a separate line at the same baseline; remove duplicate prefix while retaining the original word bbox.')
   if k in out['decisions'] and out['decisions'][k]['text']:out['decisions'][k]=decision
   elif k not in out['extra_line_corrections']:out['extra_line_corrections'][k]=decision
out['unresolved_by_page']={'10':['Tiny source Scratch labels appear to contain unusual capitalization in жеңІмпаз; literal reading retained as a candidate, human source review still needed.'],'12':['Navigation controls cover characters of беріл…н; visible fragments retained without reconstructing hidden letters.'],'27':['A MathJax loading bar occludes part of the wildcard table; source remains authoritative.'],'35':['Source MathJax loading bar obscures part of a prose line; hidden text not restored.']}
out['notes']=config['notes']+['Font matching is approximate; original static media frames are preserved.','Graphic animal and shape operands remain images; their inferred names were not inserted as original text.','Original native Tesseract layer is archived separately and was not used by either independent round.']
(P/'main_review/decisions.completed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
(P/'review/graphics.completed.json').write_text(json.dumps(graphics,ensure_ascii=False,indent=2)+'\n')
(P/'review/region_selection.json').write_text(json.dumps(dict(selected=selected,rejected_duplicate_candidates=rejected),ensure_ascii=False,indent=2)+'\n')
print('explicit decisions',len(out['decisions']),'extra',len(out['extra_line_corrections']),'selected regions',sum(map(len,selected.values())))
