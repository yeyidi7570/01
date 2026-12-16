from pathlib import Path
import json,copy
P=Path('/workspace/workbook2019p3_ocr_work');a=P/'adjudication'
x=json.loads((a/'differences.json').read_text())['items'];d=json.loads((a/'decisions.template.json').read_text());d.update(reviewer='Codex primary source-image adjudication',visual_review_pages=list(range(1,94)))
# Explicit source-reading choices keyed to the retained difference index.
A=[0,2,5,8,9,10,12,14,17,18,19,20,22,23,24,25,26,27,28,33,34,35,36,49,192,240,242,244,247,249]
B=[38,40,42,43,44,45,46,200,202,203,208,212,213,214,215,225,226,227,228,229,*range(252,262)]
# These visible fragments are retained literally before explicit fraction-region replacement.
A+=list(range(51,92))+list(range(93,107))+list(range(108,141))+list(range(142,148))+list(range(149,165))+list(range(166,171))+list(range(172,181))
# Visible Russian source watermarks; round 1 erroneously deleted them.
B += [i for i,z in enumerate(x) if z['kind']=='line' and z['page'] in [65,66,68,69,71,72,74,75,77,78] and not z['a'] and ('Книга' in z['b'] or 'учебники' in z['b'] or 'согласно' in z['b'])]
choices={i:'a' for i in A};choices.update({i:'b' for i in B})
regionsA=[1,4,6,7,11,16,21,32,37,41,47,48,50,107,148,165,171,181,182,186,190,195,199,206,216,220,224,230,234,238,239,241,245,246,250,251]
regionsB=[13,30,31,39,92,141,211,243]
regionsEmpty=[15,29,248]
for i,z in enumerate(x):
 if z['kind']=='line':
  if i==3:t=z['a'].replace('2019. - 92','2019. – 92')
  else:
   assert i in choices,(i,z)
   t=z[choices[i]]
  d['decisions'][z['key']]={'text':t,'reason':'Direct source crop comparison; retain printed glyphs, punctuation and mathematical context. Fraction fragments, where applicable, are superseded only by explicitly reviewed regions.'}
 else:
  assert i in regionsA+regionsB+regionsEmpty,(i,z)
  rs=copy.deepcopy(z['a'] if i in regionsA else z['b'] if i in regionsB else [])
  for r in rs:
   r['text']=r.pop('transcription',r.get('text',''))
   r['reason']='Primary inspected source page and localized region; literal source transcription, not a solved or corrected exercise.'
  if i==13:rs[0]['text']='t кезд. – ? сағ'
  if i==92:rs[-1]['text']='ә) бөлімі 25, 17/25-тен үлкен және 1-ден кіші.'
  if i==211:pass # axis caption already present in corrected raw line 3
  if i==250:rs[0]['text']='2/8-сі –'
  d['decisions'][z['key']]={'regions':rs,'reason':('Reject duplicate addition: already represented by active corrected source line or full formula region.' if i in regionsEmpty else 'Direct source visual comparison of region and its original geometry; retain all blank answers and printed mathematical errors.')}
# R091 is a custom literal fraction/suffix transcription, not LaTeX.
z=x[250];r=copy.deepcopy(z['a'][0]);r['text']=r.pop('transcription').replace('2/8 -сі','2/8-сі');r['reason']='Source fraction and attached Kazakh suffix; preserve following dash.'
d['decisions'][z['key']]={'regions':[r],'reason':'Source image adjudication, literal searchable transcription.'}
# Blank worksheet rules are graphics, not printed underscores. Preserve source punctuation.
for i in [42,43,44,45,46]:
 z=x[i];t=z['b'];t=t.rstrip(' ;.');t+= '.' if i==46 else ';'
 d['decisions'][z['key']]['text']=t
 d['decisions'][z['key']]['reason']='Printed blank writing rules remain blank graphics; preserve terminal punctuation without fabricating underscore characters.'
d['unresolved_by_page']={'93':['Very small publication/contact print is limited by original resolution; source preserved. AI review is not named human confirmation.']}
assert all(d['decisions'].values());(a/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('Explicit decisions:',len(d['decisions']))
