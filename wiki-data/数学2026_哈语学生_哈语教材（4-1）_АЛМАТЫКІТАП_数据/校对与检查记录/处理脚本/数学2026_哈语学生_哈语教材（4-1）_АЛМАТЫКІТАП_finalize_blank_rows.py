from pathlib import Path
import json,io,re
import fitz
from PIL import Image,ImageDraw
P=Path('/workspace/math2026p1_work');B='数学2026_哈语学生_哈语教材（4-1）_АЛМАТЫКІТАП';f=Path('/workspace/output')/(B+'_OCR.pdf');d=fitz.open(f);audit=json.loads((P/'render_audit.json').read_text());report=json.loads((P/'validation.json').read_text());changes=[]
for i,p in enumerate(d):
 data=json.loads((P/'final'/f'{i+1:03}.json').read_text());rows=[]
 for l in data['lines']:
  if '□' not in l['text'] or l['id'].startswith('math_'):continue
  x,y,x1,y1=l['bbox']
  if y1-y>110 or (x1-x)*(y1-y)>1190*1684*.08:continue
  box=[max(0,int(x)-4),max(0,int(y)-4),min(1190,int(x1)+4),min(1684,int(y1)+4)];rows.append(box)
  im=Image.open(P/'original'/f'{i+1:03}.png').crop(box);buf=io.BytesIO();im.save(buf,format='PNG');p.insert_image(fitz.Rect(box[0]*p.rect.width/1190,box[1]*p.rect.height/1684,box[2]*p.rect.width/1190,box[3]*p.rect.height/1684),stream=buf.getvalue())
 if rows:audit[i]['source_blank_formula_rows']=rows;changes.append({'page':i+1,'rows':rows,'reason':'Original empty squares and operator positions preserved; no answers filled.'})
# Two printed empty rounded response fields on PDF158 are recreated as vectors.
vector_boxes=[[187,1384,463,1434],[699,1384,974,1434]]
p=d[157]
for b in vector_boxes:
 r=fitz.Rect(b[0]*p.rect.width/1190,b[1]*p.rect.height/1684,b[2]*p.rect.width/1190,b[3]*p.rect.height/1684)
 p.draw_rect(r+(-2,-2,2,2),color=None,fill=(1,1,1),overlay=True)
 p.draw_rect(r,color=(.63,.83,.85),fill=(1,1,1),width=.85,radius=.2,overlay=True)
audit[157]['empty_rounded_vector_fields']=vector_boxes
changes.append({'page':158,'rows':vector_boxes,'reason':'Original empty rounded answer fields retained as PDF vector outlines; no values added.'})
d.saveIncr();d.close();d=fitz.open(f);missing=[];clean=lambda s:re.sub(r'\s+','',s).replace('□','')
for i,p in enumerate(d):
 data=json.loads((P/'final'/f'{i+1:03}.json').read_text());txt=clean(p.get_text())
 for l in data['lines']:
  if l['text'] and clean(l['text']) not in txt:missing.append({'page':i+1,'id':l['id'],'text':l['text']})
assert not missing,missing
for c in changes:
 i=c['page']-1;p=d[i];p.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(P/'rendered'/f'{i+1:03}.png');report['page_statistics'][i]['images']=len(p.get_images())
report['copy_line_mismatches']=missing;report['blank_formula_position_repairs']={'pages':[c['page'] for c in changes],'rows':sum(len(c['rows']) for c in changes)};(P/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(P/'render_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2));(P/'review/blank_formula_repairs.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2))
for start in range(0,172,12):
 sheet=Image.new('RGB',(1800,2700),'#edf0f2');dr=ImageDraw.Draw(sheet)
 for j,n in enumerate(range(start+1,min(start+13,173))):
  x=(j%2)*900;y=(j//2)*450;dr.text((x+8,y+4),f'PDF {n}  source / rebuild',fill='black')
  for z,folder in enumerate(['original','rendered']):
   im=Image.open(P/folder/f'{n:03}.png');im.thumbnail((300,420));sheet.paste(im,(x+80+z*390,y+24))
 sheet.save(P/'review'/f'comparison_{start//12:02}.jpg',quality=90)
print('Repaired blank formula rows',len(changes),sum(len(c['rows']) for c in changes),'copy mismatches',len(missing),flush=True)
