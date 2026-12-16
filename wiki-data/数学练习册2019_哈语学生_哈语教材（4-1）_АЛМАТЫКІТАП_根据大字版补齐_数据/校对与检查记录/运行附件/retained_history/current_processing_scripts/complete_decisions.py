from pathlib import Path
import json,copy
P=Path('/workspace/workbook2019_ocr_work');D=P/'adjudication';items=json.loads((D/'differences.json').read_text())['items'];d=json.loads((D/'decisions.template.json').read_text());d.update(reviewer='Codex main agent',visual_review_pages=list(range(1,87)))
A={4,5,11,34,60,62,69,165,166,167,168}|set(range(70,79))|set(range(80,87))|set(range(88,93))|set(range(94,114))|set(range(125,132))
B={6,12,14,31,32,33,35,36,37,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,58,59,61,63,64,65,66,67,117,118,119}|set(range(17,30))|set(range(134,154))|set(range(156,165))
assert not A&B
line_indices={i for i,x in enumerate(items) if x['kind']=='line'};assert A|B==line_indices,(line_indices-(A|B),(A|B)-line_indices)
for i,x in enumerate(items):
 if x['kind']!='line':continue
 choice='a' if i in A else 'b';reason='主审已逐页看原图及本行差异裁片；按源图可见字形、符号、空格和位置采用该版本。'
 if 17<=i<=67:reason='主审查看货币图片裁片；可清楚辨认的面额/英文照录，无法完整确认的微缩或签名误识串不作为已确认正文；原图和raw均保留。'
 if 70<=i<=78 or 94<=i<=113 or 125<=i<=131:reason='此原行由明确的同位置数学区域整体转写承接，避免分片重复；不更正原书题目中的故意错误。'
 if 80<=i<=92:reason='补页来源说明采用整行新增记录，原始行ID仍保留，避免与新增说明重复。'
 if 134<=i<=164:reason='主审直接看到原图中实际存在的浅色网站/版权水印，不能当成不存在而删除。'
 if 165<=i<=168:reason='主审另看4倍出版信息裁图：原印 Жузбаев、Матакбаева，不依语感改成 Жүзбаев、Матақбаева；破折号照录。'
 d['decisions'][x['key']]=dict(text=x[choice],reason=reason)
 if 31<=i<=67 and x[choice]=='':d['unresolved_by_page'].setdefault(str(x['page']),[]).append(dict(bbox=x['bbox'],raw_id=x['key'].split(':')[1],reason='货币图内微缩文字、签名或序列碎片无法可靠完整确认；不保留乱码为确认转写，图像与原始识别留存。'))
# Line 11:8 and 11:9 occupy one physical line; preserve full word once, with a union bbox.
x=items[4];raw=json.loads((P/'raw/011.json').read_text());bs=[l['bbox'] for l in raw['lines'] if l['id'] in ['8','9']];d['decisions'][x['key']]['bbox']=[min(b[0] for b in bs),min(b[1] for b in bs),max(b[2] for b in bs),max(b[3] for b in bs)];d['decisions'][x['key']]['reason']='原图为同一物理行，两个OCR框分割了词尾；合并同一行文本并使用两原框的并集，不把完整词塞入较小原框。'
# Explicit region choices, based on full source pages and the mathematical source crops.
R={0:'b',1:'b',2:'b',3:'b',7:'b',8:'b',9:'b',10:'b',13:'b',15:'b',16:'b',30:'b',38:'b',56:'b',57:'b',68:'reject',79:'a',87:'a',93:'a',114:'reject',115:'a',116:'custom',120:'reject',121:'reject',122:'reject',123:'reject',124:'reject',132:'reject',133:'a',154:'b',155:'b'}
assert set(R)=={i for i,x in enumerate(items) if x['kind']!='line'}
for i,ch in R.items():
 x=items[i];regions=[] if ch=='reject' else copy.deepcopy(x['a' if ch in ['a','custom'] else 'b'])
 reason='主审已直接查看整页原图并核对本区域列表；保留可见内容的完整位置，不填写任何答案。'
 if i==68:reason='两处美元符号已在原始行20、23经校对保留；拒绝再添同位置重复符号。'
 if i==114:reason='两处减号已由本页明确的竖式区域整体承接，不重复加独立行。'
 if i in [120,121,122,123,124]:reason='原始逐行框及两轮一致校对已保留全部表格/表达式文字；不以带管道符等线性化转写替换真实单元格和位置。原图与实际表格线保留。'
 if i==132:reason='等号已由72页第二个数学区域中的v =承接，不重复新增。'
 if i==116:
  # The 4 face values and 4 large corner values are visible; right-hand EURO captions fill real omissions.
  regions=copy.deepcopy(x['a']+x['b'][:4]+x['b'][11:15]);reason='保留可见面额及两个遗漏EURO字样；左下EURO已有raw行，拒绝重复。玩具包装未能确认LEGO与年龄串，不从常见品牌猜填。'
  d['unresolved_by_page'].setdefault('52',[]).append(dict(bbox=[480,245,820,350],reason='玩具包装的额外微缩品牌/年龄标记未可靠确认，保留图片，不采用推测的LEGO或6-12。'))
 if i in [87,93]:reason='直接核对补页中文来源说明，以原图可见整行和原有缺字拼写照录；不凭标准哈语补入来源标题中未显示的字。'
 for z in regions:
  z['text']=z.pop('transcription',z.get('text',''));z['reason']=reason
 d['decisions'][x['key']]=dict(regions=regions,reason=reason)
d['notes']=['86页完整源图主审已逐页检查；138处行差异的14张裁片表均已查看；31组新增/数学建议结合源图逐组裁决。','PDF36–37为原印刷35页补充，保留2021大字版来源，其他84页仍是2019原版；不把补页当原版版式。','书中用于学生判断纠错的竖式/90 см/20 м³等照录。','两轮AI独立视觉校对与主审，不冒充教师或人工确认。']
(D/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2));print('EXPLICIT_DECISIONS',len(d['decisions']))
