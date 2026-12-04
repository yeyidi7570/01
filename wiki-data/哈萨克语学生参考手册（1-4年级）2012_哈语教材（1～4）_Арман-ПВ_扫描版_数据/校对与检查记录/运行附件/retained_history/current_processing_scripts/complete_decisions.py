"""Explicit source-image decisions after viewing all 76 pages and 154 line crops."""
import json
from pathlib import Path
P=Path('/workspace/kazakh_reference2012_work');D=P/'adjudication';out=json.loads((D/'decisions.template.json').read_text());items=json.loads((D/'differences.json').read_text())['items']
A={'L006:16','L006:17','L009:44','L009:46','L009:47','L009:49','L010:20','L010:21','L010:22','L010:23','L010:37','L010:43','L010:48','L016:19','L017:9','L017:25','L017:32','L018:5','L018:9','L018:11','L019:8','L019:10','L020:17','L022:16','L023:38','L023:39','L024:22','L030:6','L030:7','L030:8','L033:17','L036:22','L036:23','L036:24','L036:25','L036:26','L063:28','L065:37','L076:4'}
for x in items:
 k=x['key']
 if x['kind']=='line':
  t=x['a'] if k in A else x['b'];reason='已对照原图裁片，保留可见文字、原书大小写、标点及语境中的西里尔字母，不据语义修订。'
  if x['page'] in [69,70]:reason='目录点引线为图形排版，正文和页数照原图；不把点引线误作句号/小数点。'
  if k in ['L006:16','L006:17']:reason='原图为同一表头横向多列，使用制表分隔，避免误写为上下多行。'
  if k=='L001:9':t='II ТАРАУ';reason='封面缩略页中可辨的罗马课章序号II，按数字而非哈语字母处理。'
  out['decisions'][k]={'text':t,'reason':reason}
 else:
  regs=x['a']
  if k=='R001:additions':regs=[]
  elif k=='R003:additions':regs=[x['b'][0]]
  elif k=='R044:additions':regs=x['b']
  elif k=='R076:additions':regs=[z for z in x['a'] if z['text']=='9']
  out['decisions'][k]={'regions':regs,'reason':'逐项对照整页和原始位置，补入实际可见的编号、标记、空格占位破折号和目录页数；遮挡的标识文字不凭词义补全。'}
out.update(reviewer_type='AI',reviewer='Codex root agent',visual_review_pages=list(range(1,77)))
out['unresolved_by_page']={str(n):[{'bbox':box,'issue':'出版社图形标识与上方分散字母部分叠压；保留可见字符和源图，不确认遮挡部分的完整拼写。','status':'needs_visual_human_review'}] for n,box in [(1,[475,1295,670,1340]),(3,[465,1335,670,1380]),(76,[515,1295,680,1340])]}
out['notes']=['主审直接查看76页完整原图联系图、5–73印刷页码放大图、全部154处行差异裁片以及10组新增区域；非教师人工确认。','目录点引线在重建中作为背景矢量/图形保存，逻辑OCR不伪造其句号数量。','原书第39页一般/专有名词栏的疑点及第43页词尾的特殊写法照录，不根据语法规范改写。','封面缩略页的不可辨字串保留raw、位置及两轮不确定记录，不用正文倒填。']
(D/'decisions.completed.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
