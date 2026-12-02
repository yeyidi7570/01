import time
from pathlib import Path
# Page 27 palette repair runs concurrently; merge only after its successful save.
while 'REBUILT 27' not in Path('/workspace/digital_literacy_work/review/palette_revision27_retry.log').read_text():
 time.sleep(1)
from pathlib import Path
import fitz,json,re,collections,math
from PIL import Image,ImageDraw
P=Path('/workspace/digital_literacy_work');B='数字素养 四年级 2024 OCR（哈语）_高有孚'
out=Path('/workspace/output')/(B+'_OCR.pdf');out.parent.mkdir(exist_ok=True);assert not out.exists()
doc=fitz.open();audits=[];base=fitz.open(P/'rebuilt_before_geometry_repair/merged_v1.pdf');changed={6,7,20,23,27,30}
for n in range(1,39):
 part=fitz.open(P/'rebuilt_pages'/f'{n:03}.pdf') if n in changed else base;doc.insert_pdf(part,from_page=0 if n in changed else n-1,to_page=0 if n in changed else n-1);audits.append(json.loads((P/'rebuilt_pages'/f'{n:03}.json').read_text()))
font=fitz.Font(fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
for n,page in enumerate(doc,1):
 if n not in changed:continue
 for xref in page.get_contents():
  st=doc.xref_stream(xref);st=re.sub(rb'BT\b.*?\bET',lambda m:b'' if re.search(rb'\b3\s+Tr\b',m.group()) else m.group(),st,flags=re.S);doc.update_stream(xref,st)
 page.insert_font(fontname='LookupUnicode',fontbuffer=font.buffer)
 lookup={l['id']:l for l in json.loads((P/'final'/f'{n:03}.json').read_text())['lines']}
 for s in audits[n-1]['spans']:
  if not s['graphic']:continue
  l=lookup[s['id']];b=l['bbox'];text=l['text'].strip();width=max(4,b[2]-b[0]);size=4.;rows=[]
  for physical in text.splitlines():
   cur=''
   for word in physical.split(' '):
    candidate=(cur+' '+word).strip()
    if cur and font.text_length(candidate,fontsize=size)>width:rows.append(cur);cur=word
    else:cur=candidate
   if cur:rows.append(cur)
  size=min(size,max(1.5,(b[3]-b[1])/max(1,len(rows))/1.2))
  for j,row in enumerate(rows):
   anchor=fitz.Point(b[0],min(page.rect.height-2,b[1]+size+j*size*1.2));sc=min(1,width/max(.1,font.text_length(row,fontsize=size)));page.insert_text(anchor,row,fontname='LookupUnicode',fontsize=size,render_mode=3,morph=(anchor,fitz.Matrix(sc,1)))
doc.set_metadata(dict(title=B,subject='PP-OCRv5 Cyrillic; two independent AI source-image reviews; native long-page layout; kk-Cyrl',author='Original textbook authors; OCR processing'))
doc.save(out,garbage=1,deflate=True);doc.close();doc=fitz.open(out)
source=fitz.open(P/'source'/(B+'.pdf'));stats=[];missing=[];fonts={};glyphs=collections.Counter();fullpage=[]
clean=lambda s:re.sub(r'\s+','',s)
render=P/'rendered';render.mkdir(exist_ok=True)
for n,page in enumerate(doc,1):
 assert page.rect==source[n-1].rect and page.rotation==source[n-1].rotation
 txt=page.get_text();glyphs.update(c for c in txt if c in 'ӘҒҚҢӨҰҮҺІәғқңөұүһі');data=json.loads((P/'final'/f'{n:03}.json').read_text())
 for l in data['lines']:
  if l['text'].strip() and clean(l['text']) not in clean(txt):missing.append(dict(page=n,id=l['id'],text=l['text']))
 traces=page.get_texttrace();visible=sum(t.get('type')!=3 for t in traces)
 for f in page.get_fonts():fonts[f[0]]=f
 for im in page.get_image_info():
  if fitz.Rect(im['bbox']).get_area()>page.rect.get_area()*.97:fullpage.append(n)
 page.get_pixmap(matrix=fitz.Matrix(.6,.6),alpha=False).save(render/f'{n:03}.png')
 stats.append(dict(page=n,text_chars=len(txt),visible_text_spans=visible,images=len(page.get_images()),vector_paths=len(page.get_drawings())))
 print('CHECKED',n,'mismatches',len(missing),flush=True)
fc=[]
for x,f in fonts.items():
 name,ext,typ,buf=doc.extract_font(x);fc.append(dict(name=name,type=typ,embedded=bool(buf)))
report=dict(pages=38,source_page_sizes_preserved=True,fonts=fc,special_glyph_counts=dict(glyphs),copy_line_mismatches=missing,full_page_body_images=fullpage,page_statistics=stats,proofreading_status='Two independent fresh AI visual proofreading rounds and root source adjudication; not human/teacher approval.',limits=['Embedded fonts approximate the original. Quantized vector backgrounds can differ in panel hue and gradient; unchanged full original page images are retained separately.','Original PDF consists of 38 variable-height electronic textbook captures; static video frames and blank playback windows remain static.','Source MathJax notifications and tiny interface labels can obscure text; these uncertainties remain recorded.','Graphic operands and software screenshots remain localized source images. Literal lookup text does not fully encode their two-dimensional structure.'])
(P/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');(P/'render_audit.json').write_text(json.dumps(audits,ensure_ascii=False,indent=2)+'\n')
# A native-size tile comparison for every source tile, including the long-page tails.
jobs=json.loads((P/'review/tile_mapping.json').read_text());comp=P/'review/comparisons';comp.mkdir(exist_ok=True)
for n in range(1,39):
 js=[j for j in jobs if j['page']==n];sheet=Image.new('RGB',(1800,370*math.ceil(len(js)/2)),'#eeeeee');dr=ImageDraw.Draw(sheet);orig=Image.open(P/'original'/f'{n:03}.png');reb=Image.open(render/f'{n:03}.png')
 for i,j in enumerate(js):
  x=i%2*900;y=i//2*370;dr.text((x+3,y+2),f'PDF {n} y={j["y"]}: source / rebuilt',fill='black')
  a=orig.crop((0,j['y'],1800,j['y']+j['height']));bb=reb.crop((0,round(j['y']*.6),reb.width,round((j['y']+j['height'])*.6)))
  for z,im in enumerate([a,bb]):im.thumbnail((450,345));sheet.paste(im,(x+z*450,y+20))
 sheet.save(comp/f'{n:03}.jpg',quality=92)
print('OUTPUT',out,'bytes',out.stat().st_size,'copy mismatches',len(missing),'full-page scans',fullpage,flush=True)
