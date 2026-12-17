from pathlib import Path
import fitz,json,re,hashlib
from PIL import Image,ImageDraw
P=Path('/workspace/workbook2019ru3_ocr_work');q=json.loads((P/'source_profile.json').read_text());source=fitz.open(q['source_pdf_path']);B=q['book'];out=Path('/workspace/output')/(B+'_OCR.pdf');out.parent.mkdir(exist_ok=True);assert not out.exists()
doc=fitz.open();stats=[]
for n,srcpage in enumerate(source,1):
 p=P/'rebuilt_pages'/f'{n:03}.pdf';assert p.exists();part=fitz.open(p);dest=doc.new_page(width=srcpage.rect.width,height=srcpage.rect.height);dest.show_pdf_page(dest.rect,part,0)
 stats.append(json.loads(p.with_suffix('.json').read_text()))
doc.set_metadata(dict(title=B,author='Source workbook: А. Б. Акпаева, Л. А. Лебедева',subject='PP-OCRv5; two independent AI visual reviews; original Russian 2019 workbook part 3; source pages preserved',keywords='ru-Cyrl, OCR, source-preserved, AI review not human confirmation'))
doc.save(out,deflate=True,garbage=4);doc.close();d=fitz.open(out);mismatches=[];fonts=[];unexpected=[];extracted=[]
clean=lambda s:re.sub(r'\s+','',s)
for n,page in enumerate(d,1):
 assert abs(page.rect.width-source[n-1].rect.width)<.001 and abs(page.rect.height-source[n-1].rect.height)<.001
 text=page.get_text();extracted.append(text);final=json.loads((P/'final_v2'/f'{n:03}.json').read_text())
 for line in final['lines']:
  if line['text'].strip() and clean(line['text']) not in clean(text):mismatches.append(dict(page=n,id=line['id'],text=line['text']))
 for f in page.get_fonts(full=True):
  info=d.extract_font(f[0]);assert info[3],(n,f)
  fonts.append(dict(page=n,name=info[0],embedded=True))
 for info in page.get_image_info():
  b=fitz.Rect(info['bbox'])
  if n not in [1] and b.get_area()>page.rect.get_area()*.85:unexpected.append(dict(page=n,bbox=info['bbox']))
(P/'rendered').mkdir(exist_ok=True)
for n,page in enumerate(d,1):page.get_pixmap(matrix=fitz.Matrix(1.25,1.25)).save(P/'rendered'/f'{n:03}.png')
for start in range(1,len(d)+1,4):
 sheet=Image.new('RGB',(1120,1530),'#dddddd');draw=ImageDraw.Draw(sheet)
 for k,n in enumerate(range(start,min(start+4,len(d)+1))):
  im=Image.open(P/'rendered'/f'{n:03}.png');im.thumbnail((540,735));x=k%2*560;y=k//2*765;draw.text((x+4,y+2),f'PDF {n}',fill='black');sheet.paste(im,(x,y+22))
 sheet.save(P/'inspection'/f'final_{start:03}.jpg',quality=90)
chars={c:sum(t.count(c) for t in extracted) for c in 'ӘҒҚҢӨҰҮҺІәғқңөұүһі'}
russian_chars={c:sum(t.count(c) for t in extracted) for c in 'ЁёЙйЪъЫыЭэ'}
report=dict(pages=len(d),pdf_path=str(out),bytes=out.stat().st_size,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),source_pdf_sha256=hashlib.sha256(Path(q['source_pdf_path']).read_bytes()).hexdigest(),all_original_page_sizes_preserved=True,all_pages_rendered=True,fonts=fonts,copy_line_mismatches=mismatches,unexpected_full_page_body_images=unexpected,kazakh_character_counts=chars,russian_character_counts=russian_chars,page_statistics=[dict(page=x['page'],native_text_lines=sum(not y['graphic'] for y in x['spans']),source_graphic_text_lines=sum(y['graphic'] for y in x['spans']),vector_paths=x['vector_paths'],grid_vectors=x['grid_vectors']) for x in stats])
(P/'review/pdf_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['fonts','page_statistics']},ensure_ascii=False,indent=2));assert not mismatches and not unexpected
