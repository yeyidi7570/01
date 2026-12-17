from pathlib import Path
import json,collections
p=Path('/workspace/workbook2019ru3_ocr_work');d=p/'adjudication';full=json.loads((d/'differences.json').read_text());by={x['key']:x for x in full['items']};choices={};partial_count=0
for part in sorted(p.glob('adjudication_[0-9]*')):
 items=json.loads((part/'differences.json').read_text())['items'];c=json.loads((part/'primary_decisions.json').read_text());assert set(c)=={x['key'] for x in items}
 for x in items:
  assert x==by[x['key']], 'Independent review inputs changed after primary comparison'
  assert x['key'] not in choices
  choices[x['key']]=c[x['key']]
 partial_count+=1
assert partial_count==6 and set(choices)==set(by)
r=choices['R091:math_regions']['regions'][0]
r['bbox']=[98,278,900,356];r['text']+='\nСколько твёрдых карандашей в наборе?';r['source_line_ids'].append('8');r['reason']='Primary enlarged original two-line paragraph after overlap validation: fraction descender overlaps question row. Retain whole two-line paragraph and every original raw ID instead of clipping or duplicating the question.'
x=json.loads((d/'decisions.template.json').read_text());x.update(reviewer_type='AI',reviewer='primary Codex agent: source visual adjudication',visual_review_pages=list(range(1,94)),decisions=choices,notes=['Original93 pages and24 contact sheets directly inspected. Primary separately inspected25 line-difference sheets across6 scoped comparisons and enlarged page12 chart.','Two fresh independent AI rounds, not human confirmation. Each proposal explicitly decided by source; no default majority choice.','Original publication inconsistencies retained: source page3 prints №1, page93 prints №2 despite volume3 cover.','Original erroneous statements, units, blank exercises and unselected circles retained; no solving.'])
(d/'decisions.completed.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');(p/'final_adjudication.json').write_text(json.dumps({'pages':93,'objects':len(choices),'counts':dict(collections.Counter(t['kind'] for t in full['items'])),'all_explicit_choices':True,'partial_inputs_verified_against_full_comparison':True,'human_confirmation_status':'not_recorded'},indent=2)+'\n');print('316 explicit source decisions validated against full input')
