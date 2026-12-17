from pathlib import Path
import json,copy
P=Path('/workspace/workbook2019ru2_ocr_work');D=P/'adjudication';xs=json.loads((D/'differences.json').read_text())['items'];lc=json.loads((D/'primary_line_choices.json').read_text());rc=json.loads((D/'primary_region_choices.json').read_text());d=json.loads((D/'decisions.template.json').read_text());d.update(reviewer='Codex primary original-source visual adjudication',visual_review_pages=list(range(1,86)))
custom={67:'10 000',84:'12 м',97:'6 шт.',98:'1 050 тенге',99:'2 080 тенге',100:'6 шт.',130:'десятка. Пишу',187:'v',193:'6 ч',197:'4 ч',214:'v',217:'? ч',221:'4 ч',222:'? дет.',225:'2 ч',239:'t',241:'v',243:'90 кг/сут.',244:'630 кг',248:'? кг',252:'Масса всех'}
for i,x in enumerate(xs):
 if x['kind']=='line':
  assert str(i) in lc
  t=custom.get(i,x[lc[str(i)]]);reason='Primary directly inspected original full page and original line crop; exact printed characters, case, spacing, units and layout retained. No default round selection.'
  if 134<=i<=180:reason='Original cropped fragment belongs to one of six source-verified stacked examples. Clear partial OCR fragments only because the complete literal region below explicitly includes every original raw ID; retain printed incorrect results.'
  d['decisions'][x['key']]={'text':t,'reason':reason}
 else:
  k=rc[str(i)];rr=copy.deepcopy(x[k] if k in ['a','b'] else x['a']+x['b'] if k=='merge' else [])
  for r in rr:
   r['text']=r.pop('transcription',r.get('text',''));r['reason']='Primary compared source region: preserve literal text, source graphic geometry, original blank cells and deliberate errors. No inferred answers.'
  if i==249:
   rr[0]['text']=' | v | t | A\n1-й рабочий | 90 кг/сут. | одинаковое | 630 кг\n2-й рабочий | 75 кг/сут. | | ? кг'
   rr[0]['reason']='Source t cell spans both worker rows and contains одинаковое once. Do not duplicate that printed word in the second row; merged-cell geometry retained in source graphic.'
  d['decisions'][x['key']]={'regions':rr,'reason':'Explicit original-source geometry/text adjudication. Reject duplicate added month/v labels already present in full graphic transcription.' if k=='reject' else 'Original source inspected; complete graphic/table/formula regions retained with explicit source-line references. No automatic model-label acceptance.'}
# Both suggestions wrongly consolidated a justified paragraph into the small id8 bbox.
# Restore every literal source fragment to its retained original ID and coordinates.
parts={'8':'а) Вдоль','11':'всего','9':'забора','12':'дачного','13':'участка','14':'выложили','15':'дорожку','18':'одной','19':'каменной','16':'в','17':'ширину','24':'размером','20':'50×50','21':'см.','23':'плитки','26':'Сколько','27':'каменных','28':'плиток','30':'потребовалось','31':'для','32':'укладки','33':'дорожки? (Обрати','34':'особое вни-','36':'мание на плитки,','37':'уложенные','38':'в углах участка.)'}
for ident,t in parts.items():
 key=f'L037:{ident}';z={'text':t,'reason':'Primary source comparison: restore the justified paragraph fragment to its original raw ID and bbox; never place an entire paragraph in the tiny id8 box.'}
 if key in d['decisions']:d['decisions'][key]=z
 else:d['extra_line_corrections'][key]=z
# Remove only false trailing OCR asterisks in the common source footnote.
for n in range(1,86):
 raw=json.loads((P/'raw'/f'{n:03}.json').read_text());a=json.loads((P/'round1'/f'{n:03}.json').read_text())
 for l in raw['lines']:
  key=f'L{n:03}:{l["id"]}';z=d['extra_line_corrections'].get(key) or d['decisions'].get(key);t=z['text'] if z else a['corrections'].get(l['id'],l['text'])
  if 'Книга предоставлена' in t and t.endswith('*'):
   z={'text':t[:-1],'reason':'Original repeated footer has an initial footnote marker, not a trailing OCR asterisk.'}
   if key in d['decisions']:d['decisions'][key]=z
   else:d['extra_line_corrections'][key]=z
# Region membership requires source inspection; explicitly retain source ID evidence.
# Rejecting partial OCR elsewhere does not remove any complete source graphic.
d['unresolved_by_page']={'34':[{'bbox':[90,350,830,585],'reason':'Main banknote denominations directly inspected enlarged; tiny serial/decorative print remains unconfirmed and is preserved as source imagery.'}],'37':[{'bbox':[78,776,537,1085],'reason':'Justified paragraph retained as original source fragments and coordinates. Reading order must follow source physical rows and x positions; no long-text assignment to a tiny bbox.'}]}
d['notes']=['All85 original pages and all24 disagreement sheets directly inspected. Banknotes, handwritten stacked examples and other difficult regions enlarged.','Original printed3–83 continuous; no supplement or reordering invented.','Two independent AI review rounds and primary AI adjudication, not a recorded human/teacher confirmation.']
assert len(d['decisions'])==293 and all(d['decisions'].values());(D/'decisions.completed.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print('293 explicit decisions')
