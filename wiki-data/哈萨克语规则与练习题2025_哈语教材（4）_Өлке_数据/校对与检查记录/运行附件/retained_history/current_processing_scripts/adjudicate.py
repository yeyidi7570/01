import json
from pathlib import Path
p=Path('/workspace/kazakh_rules2025_work');a=p/'adjudication'
d=json.loads((a/'decisions.template.json').read_text());diff=json.loads((a/'differences.json').read_text())['items']
use_a={'L008:41','L009:14','L018:39','L020:1','L029:10','L029:11','L069:20','L069:21','L095:30','L095:33','L095:38','L098:7'}
reasons={
'L008:41':'原图行末清楚包含 Ал，不删去原书连接词。',
'L018:39':'放大原图为 ширақ；不按语感改为 шырақ。',
'L020:1':'原书印刷为 дария + лар；照录，不依规范擅改后缀。',
'L029:10':'原始检测将开头破折号拆成独立行；保留独立位置，不与后文重复。',
'L029:11':'原图开头破折号保留在原ID10，ID11保留实际正文，避免重复和框外挤压。',
'L069:20':'原图 Сіз келмесіз 为单 с，照录原书，不补写。',
'L069:21':'原图 Сіздер келмесіздер 为单 с，照录原书，不按语法扩写。',
'L095:33':'破折号另有真实坐标新增记录；本行不重复加入。',
'L095:38':'行末破折号另以真实位置新增；不将其拼入原小字框。',
'L098:7':'原图分数为上标1/下标32；用相应Unicode保留其印刷形式。'}
for z in diff:
 if z['kind']=='line':
  text=z['a'] if z['key'] in use_a else z['b']
  reason=reasons.get(z['key'],'已直接对照完整原页及分歧局部：照录字符；排版拉开的词间空隙按单词分隔保存，空框保持未勾选，上标按原图保留。')
  if z['key']=='L097:67':text='Үстеу';reason='目录引导点属于版面点线，保留在原图及图形中，不将零散引导点误并入词。'
  d['decisions'][z['key']]={'text':text,'reason':reason}
 else:
  regions=[]
  if z['key']=='R047:math_regions':
   reason='原图为语言学词素图形，不是数学公式；保持原有文字行及图形，不以不完整转写替换原行。图形已列入独立渲染保留区域。'
  else:
   selected=z['a']
   if z['key']=='R100:additions':selected=[x for x in z['b'] if x['bbox'][0]>=300]+z['a']
   for r in selected:regions.append(dict(r,text=r['text'],reason='主审已在完整原页及相应局部确认该可见内容：'+r['reason']))
   reason='逐项对照原页；只合入实际缺失的可见文字/符号，不重复整段、不补遮挡内容。'
  d['decisions'][z['key']]={'regions':regions,'reason':reason}
d.update(reviewer_type='AI',reviewer='Codex root agent',visual_review_pages=list(range(1,101)),notes=['100页完整原图均经页图总览和逐页页码核对；90条文字分歧通过带原图裁片的12张清单逐条裁决，新增区域按原页核对。','两轮均为独立AI校对，不是人类或教师验收。','词素弧线、下划线、图表和复杂表格在PDF中保留局部源图，不声称已可靠结构化。','两轮一致不证明不存在同错；保留原书扫描供下游复核。'])
d['unresolved_by_page']={'100':['封底缩略图的若干装饰字母及被人物遮挡的黑板文字不可全部可靠辨认；保留完整图片，不猜写。']}
(a/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
# Main source-image inspection log, kept separate from immutable raw OCR.
profile=json.loads((p/'source_profile.json').read_text())
inspection={'pdf_sha256':profile['sha256'],'pdf_pages':100,'orientation':'all_portrait','page_size_pt':[466,582],'printed_page_mapping':{str(n):str(n-2) for n in range(5,98)},'blank_pdf_pages':[2,99],'missing_or_out_of_order_printed_pages_observed':[],'method':'All page overviews and full footer strips viewed; full-page AI reviews twice independently; root conflict crops inspected.','limits':'Visual inspection cannot prove the source has no omitted unnumbered content.','reviewer_type':'AI','human_confirmation_status':'not_recorded'}
(p/'review/scan_inspection.json').write_text(json.dumps(inspection,ensure_ascii=False,indent=2))
print('decisions',len(d['decisions']))
