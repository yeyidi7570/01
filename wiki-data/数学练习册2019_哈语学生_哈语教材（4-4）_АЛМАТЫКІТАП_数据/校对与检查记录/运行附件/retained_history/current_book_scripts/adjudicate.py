from pathlib import Path
import json,copy
P=Path('/workspace/workbook2019p4_ocr_work');D=P/'adjudication';xs=json.loads((D/'differences.json').read_text())['items'];d=json.loads((D/'decisions.template.json').read_text());d.update(reviewer='Codex primary source-image adjudication',visual_review_pages=list(range(1,88)))
A=[1,7,8,14,15,19,20,62,63,64,65,66,69,71,72,73,86,87,88,97,100,123,124,136]
B=[9,10,*range(23,48),52,53,55,56,*range(74,84),*range(90,95),*range(104,119),*range(125,136),137,138]
RA=[0,2,3,4,5,6,11,12,13,16,21,22,49,50,54,58,60,70,95,96,98,99,102,103,120,121,122]
RB=[17,18,48,51,57,59,61,68,101,119,139]
RE=[67,84,89]
for i,x in enumerate(xs):
 if x['kind']=='line':
  assert i in A+B,(i,x)
  t=x['a' if i in A else 'b']
  if i in [115,116]:t='0000'
  if i==71:t='а)'
  d['decisions'][x['key']]={'text':t,'reason':'Primary direct source crop comparison; preserve visible printed glyphs and original mathematical context. Explicit math regions alone supersede fragments.'}
 else:
  assert i in RA+RB+RE+[85],(i,x)
  rr=copy.deepcopy(x['a'] if i in RA else x['b'] if i in RB else [])
  if i==85:rr=copy.deepcopy(x['a']+x['b'])
  for r in rr:
   r['text']=r.pop('transcription',r.get('text',''));r['reason']='Primary inspected original page and local region; literal transcription with all answer spaces left blank, no solution inferred.'
   if i==11:r['text']=r['text'].replace('____________________','                    ')
   if i==21:r['text']=r['text'].replace('1/4 -ін','1/4-ін')
   if i in [103,122]:r['text']=r['text'].replace('__','  ')
  if i==48:rr=[r for r in rr if r['bbox']!=[673,304,714,332]] # numeral5 already corrected raw line8
  d['decisions'][x['key']]={'regions':rr,'reason':('Reject duplicate regions already represented by active corrected raw lines or a full mathematical replacement.' if i in RE else 'Explicit source visual adjudication of text and geometry; no default round selection or mathematical solving.')}
d['unresolved_by_page']={'43':['Original PDF42 shows printed40 and PDF43 shows printed42; suspected missing printed41 and lesson149 opening. No inferred supplement; original 87-page sequence retained.'],'75':[{'bbox':[241,500,707,539],'reason':'Four clear odometer zero glyphs transcribed as 0000 on each dial; adjacent tiny white glyph unresolved, retained only in source image. No reading/answer inferred.'}]}
assert all(d['decisions'].values());(D/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print('Explicit decisions',len(d['decisions']))
