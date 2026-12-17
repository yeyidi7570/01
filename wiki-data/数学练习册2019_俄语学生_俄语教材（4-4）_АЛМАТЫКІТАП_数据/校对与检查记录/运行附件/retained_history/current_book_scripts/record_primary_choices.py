from pathlib import Path
import json,sys
p=Path('/workspace/workbook2019ru4_ocr_work');a,b=map(int,sys.argv[1:3]);d=p/f'adjudication_{a:03}_{b:03}';items=json.loads((d/'differences.json').read_text())['items']
if (a,b)==(1,15):
 line_a=[1,2,20,21,22];line_b=[3,5,8,13,14,23,25];region_a=[0,9,11,16,17];region_b=[4,6,7,10,12,15,18,19,24];reject=[]
elif (a,b)==(16,29):
 line_a=[2,3,4,6,16];line_b=[];region_a=[0,1,7];region_b=[5,8,9,10,11,12,13,14,15,17];reject=[]
elif (a,b)==(30,43):
 line_a=[3,4,5,6,7,8,9,14];line_b=[11,20];region_a=[];region_b=[0,1,2,10,12,13,16,17,18,19,21];reject=[15]
elif (a,b)==(58,71):
 line_a=[6,21,23,25,30];line_b=[2,3,4,5,9,10,11,12,13,14,15,16,17,18,19];region_a=[0,1,7,8,22,24,26,27,28,29,31];region_b=[20];reject=[]
elif (a,b)==(44,57):
 line_a=[0,3,6,10];line_b=[];region_a=[2,5,9,12];region_b=[1,4,7,8,11,13];reject=[]
elif (a,b)==(72,85):
 line_a=list(range(3,16))+[22,23];line_b=[18,24,25];region_a=[2,17,19,26];region_b=[0,1,16,20,21];reject=[]
else:raise ValueError('No explicit primary choices for this range')
out={}
for indices,side in [(line_a,'a'),(line_b,'b')]:
 for i in indices:
  x=items[i];assert x['kind']=='line';out[x['key']]={'text':x[side],'reason':'Primary directly compared original full page and enlarged line crop: preserve source spelling/case, mathematical symbols and proper geometry; graph ticks are not prose.','selected_proposal':side}
for indices,side in [(region_a,'a'),(region_b,'b')]:
 for i in indices:
  x=items[i];assert x['kind']!='line';rs=[{'bbox':z['bbox'],'text':z.get('transcription',z.get('text','')),'source_line_ids':z.get('source_line_ids',[]),'reason':'Literal transcription directly compared with source; blank answer regions remain blank and source visual geometry retained.'} for z in x[side]];out[x['key']]={'regions':rs,'reason':'Explicit source-based region selection by primary reviewer; no inferred solution or automatic majority choice.','selected_proposal':side}
for i in reject:
 x=items[i];out[x['key']]={'regions':[],'reason':'Duplicate content already retained in accepted source-reviewed region, or non-text graphical stroke retained visually.','selected_proposal':'reject'}
if (a,b)==(16,29):
 x=items[10];old=x['a'][0];notes=x['b'][12:21];text=old['transcription'].split('50 рублей')[0].rstrip()+'\n'+'\n'.join(z['transcription'] for z in notes)
 out[x['key']]['regions']=[dict(bbox=old['bbox'],text=text,source_line_ids=old['source_line_ids'],reason='Primary magnified original coin: 1 копейка, not 1 рубль. Preserve all currency pictures and only legible note inscriptions; serial microtext uncertain.'),out[x['key']]['regions'][-1]]
 out[x['key']]['selected_proposal']='primary_combination_corrected_from_source'
if (a,b)==(72,85):
 for z in out[items[16]['key']]['regions'][:2]:
  z['text']=z['text'].replace('km/h RPM','km/h RPM 60');z['reason']='Primary directly inspected both original instruments. Retain visible RPM 60; unreadable last odometer wheel is not invented and remains uncertain.'
assert set(out)=={x['key'] for x in items};(d/'primary_decisions.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('Recorded',len(out),'explicit primary source decisions')
