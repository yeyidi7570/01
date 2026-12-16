"""Merge native-text reconstructions at exact source sizes; verify and render all pages."""
from pathlib import Path
import fitz,json,re,collections
from PIL import Image,ImageDraw
P=Path('/workspace/kazakh_reference2012_work');profile=json.loads((P/'source_profile.json').read_text());B=profile['book'];src=fitz.open(profile['source_pdf_path']);out=Path('/workspace/output')/(B+'_OCR.pdf');assert not out.exists();out.parent.mkdir(exist_ok=True)
doc=fitz.open();audits=[]
for n in range(1,77):
 part=fitz.open(P/'rebuilt_pages'/f'{n:03}.pdf');dest=doc.new_page(width=src[n-1].rect.width,height=src[n-1].rect.height)
 if part[0].get_contents():dest.show_pdf_page(dest.rect,part,0)
 audits.append(json.loads((P/'rebuilt_pages'/f'{n:03}.json').read_text()));part.close()
doc.set_metadata(dict(title=B,subject='PP-OCRv5 Cyrillic; two independent AI visual proofreading rounds, source-image adjudication. Not human approval.',creator='Retained project OCR and PDF reconstruction pipeline'))
doc.subset_fonts();doc.save(out,garbage=4,deflate=True);doc.close();doc=fitz.open(out);render=P/'rendered';render.mkdir(exist_ok=True)
missing=[];statistics=[];glyphs=collections.Counter();fontrefs=set();badfull=[];clean=lambda t:re.sub(r'\s+','',t)
for n,page in enumerate(doc,1):
 assert page.rect==src[n-1].rect and page.rotation==src[n-1].rotation
 text=page.get_text();glyphs.update(c for c in text if c in 'ӘҒҚҢӨҰҮҺІәғқңөұүһі')
 final=json.loads((P/'final_v2'/f'{n:03}.json').read_text())
 for l in final['lines']:
  if l['text'].strip() and clean(l['text']) not in clean(text):missing.append(dict(page=n,id=l['id'],text=l['text']))
 for x in page.get_fonts(full=True):fontrefs.add(x[0])
 full=any(fitz.Rect(im['bbox']).get_area()>page.rect.get_area()*.97 for im in page.get_image_info())
 if full and n not in [1,76]:badfull.append(n)
 page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(render/f'{n:03}.png')
 statistics.append(dict(page=n,text_characters=len(text),visible_text_spans=sum(t['type']!=3 for t in page.get_texttrace()),source_graphic_regions=audits[n-1]['localized_graphic_regions'],inpainted_background_tiles=audits[n-1].get('inpainted_background_tiles',[]),grid_vectors=audits[n-1].get('grid_vectors',0),full_page_cover_image=full))
fonts=[]
for xref in sorted(fontrefs):
 name,ext,typ,buf=doc.extract_font(xref);fonts.append(dict(name=name,embedded=bool(buf),type=typ))
assert all(x['embedded'] for x in fonts);assert not badfull
report=dict(pages=76,page_size_pt=list(src[0].rect)[2:],all_pages_rendered=True,copy_line_mismatches=missing,unexpected_full_page_body_images=badfull,fonts=fonts,special_glyph_counts=dict(glyphs),page_statistics=statistics,proofreading='Two independent AI source-image rounds plus root source adjudication; no human/teacher confirmation.',limits=['嵌入式字体为近似字体，扫描的逐字粗细与字形不能完全匹配。','句法/词素示意图、极短选项及封面图像保留局部原图并配可检索文字；不把二维图形误称为普通文本。','空白笔记页保持空白；封面缩略页及标识遮挡文字保留待核，不凭正文补写。'])
(P/'review/pdf_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
for start in range(1,77,4):
 c=Image.new('RGB',(1200,1640),'#ddd');d=ImageDraw.Draw(c)
 for i,n in enumerate(range(start,min(77,start+4))):
  im=Image.open(render/f'{n:03}.png').convert('RGB');im.thumbnail((595,790));x=(i%2)*600;y=(i//2)*820;d.text((x,y),f'PDF {n}',fill='black');c.paste(im,(x,y+20))
 c.save(P/'inspection'/f'final_{start:03}.jpg',quality=95)
print(json.dumps(dict(output=str(out),pages=76,bytes=out.stat().st_size,copy_line_mismatches=missing,unexpected_full_page_body_images=badfull,all_fonts_embedded=all(x['embedded'] for x in fonts)),ensure_ascii=False,indent=2))
