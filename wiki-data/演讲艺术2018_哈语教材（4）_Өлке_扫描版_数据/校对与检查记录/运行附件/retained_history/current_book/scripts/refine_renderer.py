from pathlib import Path
import json,shutil
p=Path('/workspace/speech2018_ocr_work');hist=p/'review/renderer_revision_v1';hist.mkdir(exist_ok=False)
for name in ['pdf_primitives.py','rebuild_engine.py']:shutil.copy2(p/'used_skill/scripts'/name,hist/name)
f=p/'used_skill/scripts/pdf_primitives.py';s=f.read_text();start=s.index(' counts=(mask>0).sum(axis=1);');end=s.index(' if drop_dots:',start);s=s[:start]+" # Speech2018 scan has horizontal sampling gaps inside glyphs; retain the full glyph mask.\n"+s[end:];f.write_text(s)
cfg=json.loads((p/'render_config.json').read_text())
# Explicit normal sans passages observed in the source, with original emphasis
# preserved in local mixed-style lines where a single line font would be false.
for n,lo,hi in [(13,350,720),(21,690,1000),(26,395,785),(49,730,1030),(55,380,635),(61,1170,1490),(65,330,850),(71,310,550),(77,340,515)]:
 for l in json.loads((p/'final'/f'{n:03}.json').read_text())['lines']:
  if lo<l['bbox'][1]<hi and l['text'].strip():cfg['font_overrides'].setdefault(str(n),{}).setdefault(l['id'],'SR')
for key,value in list(cfg['font_overrides'].get('5',{}).items()):
 if value=='I':cfg['font_overrides']['5'][key]='SI'
for n,ids in [(55,['22','23','24','25'])]:
 for l in json.loads((p/'final'/f'{n:03}.json').read_text())['lines']:
  if l['id'] in ids:
   b=l['bbox'];cfg['exact_text_crops'].setdefault(str(n),[]).append([max(0,int(b[0])-3),max(0,int(b[1])-3),min(1168,int(b[2])+3),min(1639,int(b[3])+3)])
cfg['notes'].append('Prototype showed abnormal flattening of source prose lines: this scan has internal horizontal sampling gaps. Local renderer retains full glyph mask rather than selecting only a dominant dark band; no OCR text/coordinates changed.')
(p/'render_config_v2.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n');print('Local full-glyph-mask revision and typography refinement recorded; prior renderer retained.')
