from pathlib import Path
import json,sys
p=Path('/workspace/speech2018_ocr_work');a,b=map(int,sys.argv[1:3]);d=p/f'adjudication_{a:03}_{b:03}';items=json.loads((d/'differences.json').read_text())['items']
if (a,b)==(1,14):
 line_a=[0,21];line_b=list(range(2,21));region_a=[1];region_b=[];reject=[]
elif (a,b)==(15,28):
 line_a=[3,5,8];line_b=[0,1,4,6];region_a=[2];region_b=[7];reject=[]
elif (a,b)==(29,42):
 line_a=[4];line_b=[1,2,3,5,6];region_a=[0];region_b=[];reject=[]
elif (a,b)==(43,56):
 line_a=[0,3,5,6];line_b=[1,4,9,10];region_a=[7,8];region_b=[2];reject=[]
elif (a,b)==(57,70):
 line_a=[0,2,3,4,5,7,8,9,11];line_b=[1,6,10,12,13,15,17];region_a=[];region_b=[14,16];reject=[]
elif (a,b)==(71,84):
 line_b=[0,1,5,8,11,12,13,20,28,30,31,47,50,51,52,54,56,57,81,85,86,91,92,112,114,115,124,128];line_a=[2,3]+[i for i in range(7,129) if i not in line_b];region_a=[4];region_b=[];reject=[6]
else:raise ValueError('Explicit source-reviewed decisions not yet recorded for this range')
out={}
for inds,side in [(line_a,'a'),(line_b,'b')]:
 for i in inds:
  x=items[i];assert x['kind']=='line';out[x['key']]={'text':x[side],'reason':'Primary directly inspected full original and enlarged disputed line. Preserve printed letters, punctuation, case and spacing; do not normalize by meaning.','selected_proposal':side}
for inds,side in [(region_a,'a'),(region_b,'b')]:
 for i in inds:
  x=items[i];assert x['kind']!='line';out[x['key']]={'regions':[{'bbox':z['bbox'],'text':z.get('transcription',z.get('text','')),'source_line_ids':z.get('source_line_ids',[]),'reason':'Direct source-based literal transcription in original geometry; no answers added.'} for z in x[side]],'reason':'Primary compared entire source region and explicit source IDs; all independent proposals retained separately.','selected_proposal':side}
for i in reject:
 x=items[i];out[x['key']]={'regions':[],'reason':'Explicitly rejected after original-source comparison; no missing text inferred.','selected_proposal':'reject'}
if (a,b)==(29,42):
 z=out[items[0]['key']]['regions'][0];z['text']='СӨЗ | ШАРТТЫ БЕЛГІЛЕР | ЛОГИКАЛЫҚ ЕКПІН\nДауыс құбылысы (екпін) | баяу | жеңді | | жеңді\n | жылдам | | | жеңді\nДауыс қаттылығы | күшею | | | жеңді\nДауыс мәнері (үн) | өзгеру | | | жеңді\nБуынға бөліп айту: | жең-ді';z['reason']='Primary enlarged original table: literal printed words only. Nontext dotted/wavy/angled voice marks and merged-cell layout retained as original graphic, not replaced with invented prose descriptions.';out[items[0]['key']]['selected_proposal']='primary_literal_table'
if (a,b)==(71,84):
 for i,text in [(8,'АНА'),(11,'ҚАЗАҚ'),(12,'ҚАЗАҚ'),(91,'ТЕХНИКАСЫ')]:
  out[items[i]['key']].update(text=text,reason='Primary inspected the original ad-title crop: literal Cyrillic letters corrected from raw lookalikes; no occluded continuation invented.',selected_proposal='primary_literal_source_correction')
 for i in line_a:
  if i>=7:out[items[i]['key']]['reason']='Primary directly viewed full back cover and all13 enlarged comparison sheets. Reject unconfirmed, occluded, alphabet-decoration or nonsensical OCR fragment; entire ad source image and both proposals retained, not silently interpreted.'
assert set(out)=={x['key'] for x in items};target=d/'primary_decisions.json';assert not target.exists();target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(len(out),'explicit decisions recorded')
