"""Merge source-layout reconstruction; retain localized graphics, validate Unicode."""
from pathlib import Path
import fitz,json,re,collections,io
from PIL import Image,ImageDraw
from restore_thin_graphics import restore
P=Path('/workspace/mathru2026p1_work');B='数学2026_俄语学生_俄语教材（4-1）_АЛМАТЫКІТАП';PW,PH=721.9199829101562,1020.;W,H=1444,2040
# Keep first candidate version, atomically promote the source-crop character repair.
old=P/'review/versions/final_revision1'
if (P/'final_revision2').exists():
 old.parent.mkdir(parents=True,exist_ok=True);assert not old.exists();(P/'final').rename(old);(P/'final_revision2').rename(P/'final')
out=Path('/workspace/output')/(B+'_OCR.pdf');out.parent.mkdir(exist_ok=True);assert not out.exists()
doc=fitz.open();audit=[]
for j in range(4):
 d=fitz.open(P/f'batch{j}.pdf');aa=json.loads((P/f'batch{j}_audit.json').read_text());assert len(d)==len(aa)==43
 doc.insert_pdf(d);audit.extend(aa)
font=fitz.Font(fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
for i,page in enumerate(doc):
 # Clear only old invisible lookup objects. Visible reconstruction is preserved.
 for x in page.get_contents():
  st=doc.xref_stream(x);st=re.sub(rb'BT\b.*?\bET',lambda m:b'' if re.search(rb'\b3\s+Tr\b',m.group()) else m.group(),st,flags=re.S);doc.update_stream(x,st)
 page.insert_font(fontname='LookupUnicode',fontbuffer=font.buffer)
 data=json.loads((P/'final'/f'{i+1:03}.json').read_text());lookup={l['id']:l for l in data['lines']}
 audit[i]['localized_source_preservation']=restore(page,data,audit[i])
 for s in audit[i]['spans']:
  if not s.get('graphic'):continue
  l=lookup.get(s['id']);text=(l['text'] if l else s['text']).strip();b=l['bbox'] if l else s.get('bbox')
  if not text or not b:continue
  x,y,x1,y1=b[0]*PW/W,b[1]*PH/H,b[2]*PW/W,b[3]*PH/H;width=max(6,x1-x);size=4.;rows=[]
  for physical in text.splitlines():
   current=''
   for word in physical.split(' '):
    candidate=(current+' '+word).strip()
    if current and font.text_length(candidate,fontsize=size)>width:rows.append(current);current=word
    else:current=candidate
   if current:rows.append(current)
  size=min(size,max(1.5,(y1-y)/max(1,len(rows))/1.2))
  for j,row in enumerate(rows):
   length=font.text_length(row,fontsize=size);sc=min(1,width/max(.01,length));anchor=fitz.Point(x,min(PH-2,y+size+j*size*1.2));page.insert_text(anchor,row,fontname='LookupUnicode',fontsize=size,render_mode=3,morph=(anchor,fitz.Matrix(sc,1)))
 if (i+1)%30==0:print('lookup restored',i+1,flush=True)
doc.set_metadata({'title':B,'subject':'PP-OCRv5; two independent AI visual proofreading rounds; source-layout reconstruction; ru-Cyrl','author':'Source textbook preserved; OCR processing'})
doc.save(out,garbage=1,deflate=True);doc.close();doc=fitz.open(out);assert len(doc)==172
stats=[];missing=[];fonts={};glyphs=collections.Counter();clean=lambda s:re.sub(r'\s+','',s).replace('□','');full_page_body_images=[]
for i,page in enumerate(doc):
 n=i+1;data=json.loads((P/'final'/f'{n:03}.json').read_text());assert abs(page.rect.width-PW)<.001 and abs(page.rect.height-PH)<.001
 txt=page.get_text();glyphs.update(c for c in txt if c in 'ЁёӘҒҚҢӨҰҮҺІәғқңөұүһі');spans=[s for b in page.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']]
 for f in page.get_fonts():fonts[f[0]]=f
 for l in data['lines']:
  if l['text'] and clean(l['text']) not in clean(txt):missing.append({'page':n,'id':l['id'],'text':l['text']})
 for im in page.get_image_info():
  rect=fitz.Rect(im['bbox'])
  if n not in [1,172] and rect.get_area()/page.rect.get_area()>.97:full_page_body_images.append(n)
 page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(P/'rendered'/f'{n:03}.png')
 stats.append({'page':n,'text_chars':len(txt),'text_spans':len(spans),'visible_text_spans':sum(s.get('alpha',255)>0 for s in spans),'images':len(page.get_images()),'vector_paths':len(page.get_drawings())})
 if n%25==0:print('rendered/checked',n,'mismatches',len(missing),flush=True)
fontchecks=[]
for x,f in fonts.items():
 name,ext,typ,buf=doc.extract_font(x);fontchecks.append({'name':name,'type':typ,'embedded':bool(buf)})
report={'pages':172,'source_page_sizes_preserved':True,'fonts':fontchecks,'special_glyph_counts':dict(glyphs),'copy_line_mismatches':missing,'full_page_body_images':full_page_body_images,'page_statistics':stats,'proofreading_status':'two independent AI rounds and root source adjudication; not human teacher approval','limits':['Fonts are approximated using embedded Cyrillic-capable fonts.','Complex vertical arithmetic, fractions, charts and tables retain localized source images with literal searchable Unicode transcription; copying is not guaranteed to preserve 2D layout.','Unreadable tiny decorative/embedded text remains flagged; original source images are retained.']}
(P/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(P/'render_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2));print('OUTPUT',out,out.stat().st_size,'copy mismatches',len(missing),flush=True)
# Every page is paired against its original at the same display size.
for start in range(1,173,6):
 sheet=Image.new('RGB',(1500,3*730),'#edf0f2');draw=ImageDraw.Draw(sheet)
 for j,n in enumerate(range(start,min(start+6,173))):
  x=(j%2)*750;y=(j//2)*730;draw.text((x+8,y+3),f'PDF {n} source / rebuilt',fill='black')
  for z,folder in enumerate(['original','rendered']):
   im=Image.open(P/folder/f'{n:03}.png');im.thumbnail((365,700));sheet.paste(im,(x+z*375,y+25))
 sheet.save(P/'review'/f'comparison_{start:03}.jpg',quality=92)
