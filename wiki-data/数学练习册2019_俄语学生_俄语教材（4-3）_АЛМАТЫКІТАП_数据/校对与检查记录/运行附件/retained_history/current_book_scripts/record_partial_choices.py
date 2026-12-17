from pathlib import Path
import json,sys
p=Path('/workspace/workbook2019ru3_ocr_work');a,b=map(int,sys.argv[1:3]);d=p/f'adjudication_{a:03}_{b:03}';items=json.loads((d/'differences.json').read_text())['items']
if (a,b)==(1,16):
 line_a=[0,2,3,4,5,7,17,19,20,21,22,23,24,25,26,28,29,33,34,35,36]
 region_a=[1,6,8,9,10,11,12,13,14,15,16,18,32,37];region_b=[27,31];reject=[30]
elif (a,b)==(17,32):
 line_a=[1,2,3,6,10,11,12,13,14,15,16,17,21,22,23,29,30,31,32,34,36,37,38,39,40,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,78,79,80,81,82,83,86,87,88,89,90,91,94,95,96,97,98,99,100,101,102,103,104]
 region_a=[0,35,106,107];region_b=[5,8,19,28,33,41,58,77,85,93,105];reject=[4,7,18,27,57,84,92]
elif (a,b)==(33,48):
 line_a=[25,26,27,30,31,32,33,34,36,38,40,43,44,45,46,47,49,59,60,61,62]
 line_b=[0,1,2,5,6,7,8,9,10,11,12,13,14,16,17,18,23,24,28,29,35,37,39,41,42,48,50,52,53,54,55,56,57,66,67,68,69,72,73,74,75,76,77,78,79,81,82,83,84,85]
 region_a=[21];region_b=[3,4,15,19,20,22,51,58,64,65,71,80,86];reject=[63,70]
elif (a,b)==(49,63):
 line_a=[1,2,5,7];line_b=[11]
 region_a=[8,9,10,12,13,16,18];region_b=[0,4,6,14,15,17,19];reject=[3]
elif (a,b)==(64,78):
 line_a=[9,16];line_b=[4,5,8,13,14,22,23]
 region_a=[0,1,2,3,6,7,10,11,12,15,18,19,20,24,25];region_b=[17,21];reject=[]
elif (a,b)==(79,93):
 line_a=[1,2,10,11,12,13,18,19,20,34,35];line_b=[6,23,24,25,26,27,28,29,30,33]
 region_a=[0,4,5,7,8,9,16,17,22,31,32,36];region_b=[3,15,21];reject=[14]
else:raise ValueError('No primary choices recorded for this range')
out={}
for i in line_a:
 x=items[i];assert x['kind']=='line';out[x['key']]={'text':x['a'],'reason':'Primary directly compared original page and enlarged line crop: correct source Cyrillic spelling, case, unit or printed symbol retained.','selected_proposal':'a'}
if (a,b) in [(33,48),(49,63),(64,78),(79,93)]:
 for i in line_b:
  x=items[i];out[x['key']]={'text':x['b'],'reason':'Primary directly compared original source and enlarged crop; restore literal Cyrillic labels/units and original line geometry without consolidating a paragraph into one small box.','selected_proposal':'b'}
if (a,b)==(17,32):
 for i in [9,20,24,25,26]:
  x=items[i];out[x['key']]={'text':x['b'],'reason':'Original movement diagrams use Latin point labels A/B/C/D/E; keep point references consistent with mathematical labels.','selected_proposal':'b'}
for indices,side in [(region_a,'a'),(region_b,'b')]:
 for i in indices:
  x=items[i];assert x['kind']!='line';rs=[]
  for z in x[side]:rs.append({'bbox':z['bbox'],'text':z.get('transcription',z.get('text','')),'reason':'Primary compared complete original source: literal labels/cells retained, blank answers unfilled.','source_line_ids':z.get('source_line_ids',[])})
  out[x['key']]={'regions':rs,'reason':'Source-verified explicit region selection; mathematical or chart appearance retained as local original imagery.','selected_proposal':side}
for i in reject:
 x=items[i];out[x['key']]={'regions':[],'reason':'Reject duplicate material already represented by accepted source-reviewed regions, or blank ruled line represented graphically; no source content discarded.','selected_proposal':'reject'}
if (a,b)==(79,93):
 for i in [24,26,28,30]:
  x=items[i];out[x['key']]={'text':'см.','reason':'Original form shows lowercase Cyrillic см. in its own raw bbox. Keep unit separate from question fragment; do not squeeze entire label and blank into one small box.','selected_proposal':'primary_custom'}
assert set(out)=={x['key'] for x in items}
if (a,b)==(1,16):out['R012:math_regions']['reason']='Enlarged original chart inspected directly: printed axis jumps from2500 to1500; do not invent2000. Preserve all Russian animal labels and original grid.'
(d/'primary_decisions.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('Explicit primary decisions',len(out))
