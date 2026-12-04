from pathlib import Path
import fitz,json,re,collections
from PIL import Image,ImageDraw
P=Path('/workspace/kazakh_rules2025_work');B=json.loads((P/'source_profile.json').read_text())['book']
out=Path('/workspace/output')/(B+'_OCR.pdf');assert not out.exists()
doc=fitz.open();font=fitz.Font(fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');audits=[]
for n in range(1,101):
 part=fitz.open(P/'rebuilt_pages'/f'{n:03}.pdf');a=json.loads((P/'rebuilt_pages'/f'{n:03}.json').read_text());page=part[0]
 for xref in page.get_contents():
  st=part.xref_stream(xref);st=re.sub(rb'BT\b.*?\bET',lambda m:b'' if re.search(rb'\b3\s+Tr\b',m.group()) else m.group(),st,flags=re.S);part.update_stream(xref,st)
 page.insert_font(fontname='LookupUnicode',fontbuffer=font.buffer)
 lookup={l['id']:l for l in json.loads((P/'final'/f'{n:03}.json').read_text())['lines']}
 for s in a['spans']:
  if not s['graphic']:continue
  l=lookup[s['id']];b=l['bbox'];rows=l['text'].strip().splitlines();fs=min(18,max(2,(b[3]-b[1])/max(1,len(rows))*.65))
  for j,row in enumerate(rows):
   point=fitz.Point(b[0],b[1]+fs*(j+1));sc=min(1,(b[2]-b[0])/max(.1,font.text_length(row,fontsize=fs)))
   page.insert_text(point,row,fontname='LookupUnicode',fontsize=fs,render_mode=3,morph=(point,fitz.Matrix(sc,1)))
 dest=doc.new_page(width=466,height=582);dest.show_pdf_page(dest.rect,part,0)
 audits.append(a)
 part.close()
doc.set_metadata(dict(title=B,subject='PP-OCRv5 Cyrillic; two independent AI visual proofreading rounds and source adjudication; not human approval; original scan retained in companion data.',author='Мұқшева А.Б.; Ибрагимова Қ.Т.',creator='Retained project OCR and PDF reconstruction pipeline'))
doc.subset_fonts();doc.save(out,garbage=4,deflate=True);doc.close();doc=fitz.open(out)
render=P/'rendered';render.mkdir(exist_ok=True)
missing=[];statistics=[];glyphs=collections.Counter();fontrefs=set();badfull=[]
clean=lambda t:re.sub(r'\s+','',t)
for n,page in enumerate(doc,1):
 assert page.rect.width==466 and page.rect.height==582 and page.rotation==0
 text=page.get_text();glyphs.update(c for c in text if c in 'ӘҒҚҢӨҰҮҺІәғқңөұүһі')
 final=json.loads((P/'final'/f'{n:03}.json').read_text())
 for l in final['lines']:
  if l['text'].strip() and clean(l['text']) not in clean(text):missing.append(dict(page=n,id=l['id'],text=l['text']))
 for x in page.get_fonts(full=True):fontrefs.add(x[0])
 full=any(fitz.Rect(im['bbox']).get_area()>page.rect.get_area()*.97 for im in page.get_image_info())
 if full and n not in [1,100]:badfull.append(n)
 page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(render/f'{n:03}.png')
 statistics.append(dict(page=n,text_characters=len(text),visible_text_spans=sum(t['type']!=3 for t in page.get_texttrace()),source_graphic_regions=audits[n-1]['localized_graphic_regions'],full_page_cover_image=full))
fonts=[]
for xref in sorted(fontrefs):
 name,ext,typ,buf=doc.extract_font(xref);fonts.append(dict(name=name,embedded=bool(buf),type=typ))
assert all(x['embedded'] for x in fonts)
assert not badfull,badfull
report=dict(pages=100,page_size_pt=[466,582],all_pages_rendered=True,copy_line_mismatches=missing,unexpected_full_page_body_images=badfull,fonts=fonts,special_glyph_counts=dict(glyphs),page_statistics=statistics,proofreading='Two independent AI source-image rounds plus root source adjudication; no human/teacher confirmation.',limits=['字体为嵌入式近似字体，混合粗斜体和扫描字形不能保证逐字一致。','复杂表格、词素弧线、下划线示例和图示保留局部原图及可检索文字，不声称二维结构已可靠还原。','封底缩略图的遮挡文字与少量装饰字母、PDF21的一个词保留待核；原始页图及两轮记录另行留存。'])
(P/'review/pdf_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
for start in range(1,101,6):
 c=Image.new('RGB',(1500,1300),'#ddd');d=ImageDraw.Draw(c)
 for i,n in enumerate(range(start,min(101,start+6))):
  im=Image.open(render/f'{n:03}.png').convert('RGB');im.thumbnail((495,620));x=(i%3)*500;y=(i//3)*650;d.text((x,y),f'PDF {n}',fill='black');c.paste(im,(x,y+20))
 c.save(P/'inspection'/f'rebuilt_{start:03}.jpg',quality=95)
print(json.dumps(dict(output=str(out),pages=100,copy_line_mismatches=missing,unexpected_full_page_body_images=badfull,font_variants=len(fonts),all_fonts_embedded=all(x['embedded'] for x in fonts)),ensure_ascii=False,indent=2))
