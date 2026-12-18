from pathlib import Path
import json,re
p=Path('/workspace/speech2018_ocr_work');c=json.loads((p/'render_config_v2.json').read_text());c['exact_text_crops'].setdefault('55',[]).append([125,315,1025,500])
# Source-confirmed numbered task blocks on the final lessons use bold sans.
for n in range(71,81):
 ls=sorted([z for z in json.loads((p/'final'/f'{n:03}.json').read_text())['lines'] if z['text'].strip()],key=lambda z:(z['bbox'][1],z['bbox'][0]));active=False;last_bottom=-100
 for l in ls:
  text=l['text'].strip();b=l['bbox']
  if re.match(r'^[1-9]\.\s',text) or text.startswith('* '):active=True
  elif b[1]-last_bottom>18:active=False
  if active:c['font_overrides'].setdefault(str(n),{})[l['id']]='SB'
  last_bottom=b[3]
# Keep mixed-weight quotation lines literally rather than guessing inline runs.
for n in [78,79,82]:
 ls=json.loads((p/'final'/f'{n:03}.json').read_text())['lines']
 for i,l in enumerate(ls):
  target=(n==78 and ('Сен ' in l['text'] or 'Сенімен ' in l['text'] or 'мыз. Сенімен' in l['text'])) or (n==79 and any(z in l['text'] for z in ['Күллі адам','Еріншектік','Залымдық','Надандық','білім-ғылымның'])) or (n==82 and 900<l['bbox'][1]<1240)
  if target:
   b=l['bbox'];c['exact_text_crops'].setdefault(str(n),[]).append([max(0,int(b[0])-3),max(0,int(b[1])-3),min(1168,int(b[2])+3),min(1639,int(b[3])+3)])
c['notes'].append('Final prototype check: preserve the mixed sans/italic definition on55 and source mixed-weight thesis/publication rows; numbered task blocks71–80 matched to source bold sans.')
(p/'render_config_v3.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
