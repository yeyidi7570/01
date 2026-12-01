from pathlib import Path
import json,re,collections
import fitz
from PIL import Image,ImageDraw
from restore_thin_graphics import restore
P=Path('/workspace/mathru2026p1_work');B='数学2026_俄语学生_俄语教材（4-1）_АЛМАТЫКІТАП';out=Path('/workspace/output')/(B+'_OCR.pdf');PW,PH=721.9199829101562,1020.;W,H=1444,2040
oldfinal=P/'review/versions/final_revision2';assert not oldfinal.exists();(P/'final').rename(oldfinal);(P/'final_revision3').rename(P/'final')
doc=fitz.open(out);rep=fitz.open(P/'repair_photos.pdf');audit=json.loads((P/'render_audit.json').read_text());ra=json.loads((P/'repair_photos_audit.json').read_text());font=fitz.Font(fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
for k,n in enumerate([16,33,34,37]):
 doc.delete_page(n-1);doc.insert_pdf(rep,from_page=k,to_page=k,start_at=n-1);page=doc[n-1];a=ra[k]
 for x in page.get_contents():
  st=doc.xref_stream(x);st=re.sub(rb'BT\b.*?\bET',lambda m:b'' if re.search(rb'\b3\s+Tr\b',m.group()) else m.group(),st,flags=re.S);doc.update_stream(x,st)
 page.insert_font(fontname='LookupUnicode',fontbuffer=font.buffer);data=json.loads((P/'final'/f'{n:03}.json').read_text());lookup={l['id']:l for l in data['lines']};a['localized_source_preservation']=restore(page,data,a)
 for span in a['spans']:
  if not span.get('graphic'):continue
  l=lookup.get(span['id']);text=(l['text'] if l else span['text']).strip();b=l['bbox'] if l else span.get('bbox')
  if not text or not b:continue
  x,y,x1,y1=b[0]*PW/W,b[1]*PH/H,b[2]*PW/W,b[3]*PH/H;width=max(6,x1-x);size=4.;rows=[]
  for physical in text.splitlines():
   current=''
   for word in physical.split(' '):
    cand=(current+' '+word).strip()
    if current and font.text_length(cand,fontsize=size)>width:rows.append(current);current=word
    else:current=cand
   if current:rows.append(current)
  size=min(size,max(1.5,(y1-y)/max(1,len(rows))/1.2))
  for j,row in enumerate(rows):
   sc=min(1,width/max(.01,font.text_length(row,fontsize=size)));anchor=fitz.Point(x,min(PH-2,y+size+j*size*1.2));page.insert_text(anchor,row,fontname='LookupUnicode',fontsize=size,render_mode=3,morph=(anchor,fitz.Matrix(sc,1)))
 audit[n-1]=a
 page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(P/'rendered'/f'{n:03}.png')
new=P/'final_repaired.pdf';assert not new.exists();doc.save(new,garbage=1,deflate=True);doc.close();oldout=P/'review/versions/render_revision2.pdf';out.rename(oldout);new.rename(out)
doc=fitz.open(out);report=json.loads((P/'validation.json').read_text());report['copy_line_mismatches']=[];fonts={};stats=[];clean=lambda s:re.sub(r'\s+','',s).replace('□','')
for i,page in enumerate(doc):
 n=i+1;data=json.loads((P/'final'/f'{n:03}.json').read_text());text=page.get_text();assert abs(page.rect.width-PW)<.001 and abs(page.rect.height-PH)<.001
 for l in data['lines']:
  if l['text'] and clean(l['text']) not in clean(text):report['copy_line_mismatches'].append(dict(page=n,id=l['id'],text=l['text']))
 for f in page.get_fonts():fonts[f[0]]=f
 spans=[s for b in page.get_text('dict')['blocks'] if b['type']==0 for l in b['lines'] for s in l['spans']]
 stats.append(dict(page=n,text_chars=len(text),text_spans=len(spans),visible_text_spans=sum(s.get('alpha',255)>0 for s in spans),images=len(page.get_images()),vector_paths=len(page.get_drawings())))
fontchecks=[]
for x,f in fonts.items():
 name,ext,typ,buf=doc.extract_font(x);fontchecks.append(dict(name=name,type=typ,embedded=bool(buf)))
report.update(fonts=fontchecks,page_statistics=stats,repaired_source_photograph_pages=[16,33,34,37],copy_checked_again_after_repairs=True)
(P/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));(P/'render_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
for start in [13,31,37]:
 sheet=Image.new('RGB',(1500,2190),'#edf0f2');draw=ImageDraw.Draw(sheet)
 for j,n in enumerate(range(start,start+6)):
  x=j%2*750;y=j//2*730;draw.text((x+8,y+3),f'PDF {n} source / rebuilt',fill='black')
  for z,folder in enumerate(['original','rendered']):
   im=Image.open(P/folder/f'{n:03}.png');im.thumbnail((365,700));sheet.paste(im,(x+z*375,y+25))
 sheet.save(P/'review'/f'comparison_{start:03}.jpg',quality=92)
print('Final repaired PDF',out.stat().st_size,'copy mismatches',report['copy_line_mismatches'],flush=True)
assert not report['copy_line_mismatches'];assert all(f['embedded'] for f in fontchecks)
