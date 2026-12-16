from pathlib import Path
import json,re,copy
P=Path('/workspace/workbook2019p2_ocr_work');D=P/'adjudication';items=json.loads((D/'differences.json').read_text())['items'];out=json.loads((D/'decisions.template.json').read_text())
out.update(reviewer_type='AI',reviewer='primary Codex agent; direct original scan comparison',visual_review_pages=list(range(1,86)))
# Explicit source-reviewed choices for every differing raw line, never a default vote.
choices={0:'b',2:'b',3:'b',4:'b',7:'b',8:'a',9:'a',10:'a',11:'b',12:'b',13:'a',15:'a',16:'a',17:'a',18:'a',19:'a',20:'a',21:'a',22:'a',23:'a',24:'a',25:'a',26:'a',27:'a',28:'a',29:'a',30:'a',31:'a',33:'b',34:'a',36:'a',37:'a',38:'a',39:'a',40:'a',43:'b',44:'a',49:'a',50:'a',51:'a',52:'a',55:'a',56:'a',57:'a',58:'a',60:'a',61:'a',62:'a',63:'a',64:'a',65:'a',66:'a',67:'a',68:'a',69:'a',70:'a',71:'a'}
for i,d in enumerate(items):
 if d['kind']!='line':continue
 assert i in choices
 text=d[choices[i]];reason='主AI直接查看原图及分歧裁图，保留所见文字、空格、符号与原书措辞；不依据运算或语感改题。'
 if d['page']==47:
  text=re.sub(r'_{2,}',' ',text).strip();reason='空白横线是作答区而非印刷下划线字符，保留矢量横线；只转写实际字词及标点，不填答案。'
 if i in [9,10,49]:text=text.replace(' – ',' — ');reason='按原图保留长破折号；数学变量a/c使用Latin，不套用正文西里尔转换。'
 if i in [61,62]:text=text.replace('Жұзбаев','Жузбаев');reason='主AI放大原图确认姓名印作Жузбаев；两轮均误改为特殊字母，不能按语感修改原书姓名。'
 out['decisions'][d['key']]={'text':text,'reason':reason}
# Explicit decisions for all 15 region groups.
regions={1:('a',None),5:('b',None),6:('a',None),14:('a',None),32:('a',None),35:('a',None),41:('a',[]),42:('a',None),45:('a',None),46:('a',None),47:('a',None),48:('a',None),53:('a',None),54:('b',None),59:('a',None)}
# There are 15 region objects; their lists may contain many separate visual regions.
for i,d in enumerate(items):
 if d['kind']=='line':continue
 assert i in regions,(i,d['key'])
 side,override=regions[i];arr=copy.deepcopy(d[side] if override is None else override)
 for z in arr:
  z['text']=z.pop('transcription',z.get('text',''));z['reason']='按原始完整扫描及必要放大区域直接确认的字面内容；保留空框与原书错误，不补答案。'
 out['decisions'][d['key']]={'regions':arr,'reason':'主AI看图裁决并消重；补入可见漏识别区域。'+('该漏行已包含在本页math区域，不重复添加。' if i==41 else '')}
# Both reviewers expanded narrow cover fragments; correct only the final geometry.
for lid,bbox in [('6',[185,1182,770,1200]),('7',[75,1200,890,1219])]:
 r=json.loads((P/'round1/001.json').read_text())['corrections'][lid]
 out['extra_line_corrections']['L001:'+lid]={'text':r,'bbox':bbox,'reason':'完整封面水印直接可见；两轮完整转写不能塞进原始局部碎片窄框。'}
# A visually confirmed error shared by both rounds.
out['extra_line_corrections']['L085:17']={'text':'Беттеуші / Верстка – Г. А. Матакбаева','reason':'主AI直接放大版权页；原书印作Матакбаева，不改成两轮共同误猜的Матақбаева。'}
# Preserve blank writing lines in the graphics rather than fake underscore strings.
r=json.loads((P/'raw/047.json').read_text());a=json.loads((P/'round1/047.json').read_text())
for l in r['lines']:
 t=a['corrections'].get(l['id'],l['text'])
 if re.search(r'_{2,}',t):
  key='L047:'+l['id'];new=re.sub(r'_{2,}',' ',t).strip()
  record={'text':new,'reason':'按原图，长横线留作空白作答区，不将OCR占位下划线当成原文文字；原图及矢量线保留。'}
  if key in out['decisions']:out['decisions'][key]=record
  else:out['extra_line_corrections'][key]=record
out['unresolved_by_page']={'34':[{'bbox':[150,350,810,565],'reason':'钞票微缩字和序列无法全部可靠确认；六处清晰面额补入，其他细节保留原图/raw，未猜补。'}]}
out['notes']=['All 85 original pages directly viewed in 22 contact sheets. All 57 line differences viewed in 6 crop sheets; 15 region groups compared with full original scans, with enlarged pages 34,48,52,78 and85.','Two AI rounds do not constitute human/teacher confirmation.','Printed intentional incorrect arithmetic examples are copied, not solved.','Source text, scans and both review rounds remain immutable.']
assert len(out['decisions'])==len(items) and all(out['decisions'].values())
(D/'decisions.completed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('Explicit decisions',len(items),'line choices',len(choices),'region groups',len(regions))
