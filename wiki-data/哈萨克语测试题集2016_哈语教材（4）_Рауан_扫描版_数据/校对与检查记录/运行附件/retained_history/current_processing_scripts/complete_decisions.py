import json
from pathlib import Path
P=Path('/workspace/kazakh_tests2016_work');D=P/'adjudication';d=json.loads((D/'decisions.template.json').read_text());items=json.loads((D/'differences.json').read_text())['items']
# Explicit choices after source-sheet review. Keep the separate source checkbox IDs
# where round A already carries them; no duplicated checkbox additions.
b_keys={'L006:7','L006:42','L009:3','L040:17','L040:18','L040:19','L040:21','L040:22','L040:23','L040:24','L040:47','L040:58','L040:59','L040:60','L040:61','L040:65','L041:34','L041:40','L041:44','L041:122','L041:172','L041:184','L041:232','L042:17','L042:60','L042:62','L042:71','L042:223','L042:226','L042:247','L042:251','L044:35','L044:39'}
# Contents leaders are graphical rules rather than an invented count of periods.
b_keys|={f'L041:{i}' for i in [1,3,4,6,7,10,12,13,15,17,18,20,22,24,26,28,29]}
for x in items:
 k=x['key'];reason='原始扫描对照：保留可见文字、标点与符号；不按语义修订原书。'
 if x['kind']=='line':
  val=x['b'] if k in b_keys else x['a'];d['decisions'][k]={'text':val,'reason':reason}
 else:
  regs=x['a']
  # Alternative proposals for these boxes are already represented by the
  # selected full line including its square; retain only the independent rule.
  if k in ['R013:additions','R014:additions']:regs=[]
  d['decisions'][k]={'regions':regs,'reason':'逐项查看原图；补回实际存在的方框、填空线、目录页数和条码文字；排除已由完整行表示的重复框。'}
d.update(reviewer_type='AI',reviewer='Codex root agent',visual_review_pages=list(range(1,45)))
d['notes']=['主 agent 查看44页原图版面及全部85处行差异原图裁片，裁决15组区域差异。两轮为独立AI校对，不是人工确认。','印刷页1–40对应PDF页3–42；第2、43页为空白；不修订原书答案及特殊拼写。','目录点引线作为视觉排版保留，不以省略号数量伪造逐字内容。']
(D/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
