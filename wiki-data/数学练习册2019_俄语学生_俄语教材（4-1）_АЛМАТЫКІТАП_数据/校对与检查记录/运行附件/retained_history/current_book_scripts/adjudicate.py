from pathlib import Path
import json,copy
P=Path('/workspace/workbook2019ru1_ocr_work');D=P/'adjudication';xs=json.loads((D/'differences.json').read_text())['items'];d=json.loads((D/'decisions.template.json').read_text());d.update(reviewer='Codex primary direct source-image adjudication',visual_review_pages=list(range(1,86)))
A=[0,2,3,4,7,8,9,10,11,12,13,14,15,16,17,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,46,53,54,55,56,60,61,62,63,64,65,67,74,75,77,88,106,109,111,123,124,125,126,132,136,137,138,139,140,141,144,145,146,148,149,150,152,154,155,158,159,160,163,164,165,167,168,169,170,171,172,173]
B=[6,66,71,73,81,82,83,84,85,86,102,103,105,114,115,117,142,153]
RA=[5,19,20,21,22,23,25,45,47,48,50,51,52,58,59,68,69,70,72,78,79,80,87,90,91,93,94,97,99,107,108,110,113,116,118,119,120,121,122,128,129,130,131,135,143,147,151,156,157,161,162,166]
RB=[1,24,49,57,89,92,95,96,98,100,101,104,127,134]
RE=[18,133]
for i,x in enumerate(xs):
 if x['kind']=='line':
  assert i in A+B,(i,x)
  text=x['a' if i in A else 'b']
  d['decisions'][x['key']]={'text':text,'reason':'Primary inspected original full page and this original line crop. Preserve printed spelling, source-aligned fragments, mathematical operators and explicitly Latin set names. Real pale watermark text must not be deleted; no generic round preference.'}
 else:
  assert i in RA+RB+RE+[76,112],(i,x)
  rr=copy.deepcopy(x['a'] if i in RA else x['b'] if i in RB else [])
  if i==76:rr=copy.deepcopy(x['b']+[x['a'][0]])
  if i==112:rr=copy.deepcopy(x['a'][:4])
  for r in rr:
   r['text']=r.pop('transcription',r.get('text',''));r['reason']='Primary inspected the original page and selected local graphic: literal text with source geometry retained, blank cells unfilled, no solved answers or explanation added.'
  d['decisions'][x['key']]={'regions':rr,'reason':('Reject: blank answer rules are graphical lines, or t= already belongs to an explicitly reviewed complete formula region. No duplicate literal additions.' if i in RE else 'Explicit comparison with original source; retain tables, superscripts, fractions, printed incorrect examples and original answer geometry. No implicit round selection.')}
# A common faint footer has no trailing asterisk: the leading footnote marker remains.
for n in range(1,86):
 raw=json.loads((P/'raw'/f'{n:03}.json').read_text());a=json.loads((P/'round1'/f'{n:03}.json').read_text())
 for l in raw['lines']:
  key=f'L{n:03}:{l["id"]}';z=d['decisions'].get(key);text=z['text'] if z else a['corrections'].get(l['id'],l['text'])
  if 'Книга предоставлена' in text and text.endswith('*'):
   change={'text':text[:-1],'reason':'Primary compared the repeated original source footer: only the initial footnote asterisk is printed; trailing OCR asterisk is false.'}
   if z:d['decisions'][key]=change
   else:d['extra_line_corrections'][key]=change
# Preserve all unresolved source-resolution issues from both independent rounds.
d['unresolved_by_page']={'51':[{'bbox':[75,210,865,400],'reason':'Banknote denominations are legible. Tiny packaging age/product labels remain source graphics; conflicting proposed 6-12 locations were not promoted to confirmed text.'}],'85':[{'bbox':[90,120,900,1110],'reason':'Bilingual colophon checked at enlarged source resolution. Tiny typography remains subject to human review; visual source is retained.'}]}
d['notes']=['All85 full original pages and all11 disagreement sheets directly inspected. Additional enlarged currency, area-unit and colophon crops inspected.','Printed pages3–83 continuous; no missing-page supplement inferred.','Original deliberate incorrect arithmetic and incomplete blanks retained.','This is AI source-based adjudication, not a recorded teacher/human confirmation.']
assert len(d['decisions'])==174 and all(d['decisions'].values());(D/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print('Explicit decisions:',len(d['decisions']))
