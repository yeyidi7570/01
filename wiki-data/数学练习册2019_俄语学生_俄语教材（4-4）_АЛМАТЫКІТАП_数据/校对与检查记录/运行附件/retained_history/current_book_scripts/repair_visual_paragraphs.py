from pathlib import Path
import json,shutil
from PIL import Image,ImageDraw
p=Path('/workspace/workbook2019ru4_ocr_work');old=p/'candidate_v2';old.mkdir(exist_ok=False)
for f in list((p/'inspection').glob('final_*.jpg')):shutil.copy2(f,old/f.name)
pdf=Path('/workspace/output')/(json.loads((p/'source_profile.json').read_text())['book']+'_OCR.pdf');shutil.move(pdf,old/pdf.name);shutil.copy2(p/'review/pdf_validation.json',old/'pdf_validation.json')
regions={'24':[[66,169,828,265]],'53':[[80,279,890,421]],'77':[[96,60,906,137]]}
(p/'review/exact_faint_text_crops.json').write_text(json.dumps({'regions':regions,'reason':'Primary rendered every page and found clipping/overlap in these original-source paragraph areas; retain only local source image plus exact searchable corrected text. No complete body page raster substituted.'},ensure_ascii=False,indent=2)+'\n')
sheet=Image.new('RGB',(1000,650),'#dddddd');dr=ImageDraw.Draw(sheet);y=0
for n,bs in regions.items():
 for b in bs:
  im=Image.open(p/'original'/f'{int(n):03}.png').crop(b);im.thumbnail((970,175));dr.text((5,y+5),f'Original PDF {n}',fill='black');sheet.paste(im,(5,y+25));y+=210
sheet.save(p/'inspection/paragraph_sources.png')
record={'changed_pages':[24,53,77],'preserved_initial_pdf':str(old/pdf.name),'reason_by_page':{'24':'Blurb middle line clipped by reconstruction masking.','53':'латинского алфавита. line clipped by neighboring masks.','77':'Adjacent original line fragments overlap when fitted separately.'},'repair':'Source-aligned local paragraph graphics with literal searchable text, final_v2 OCR unchanged.','originals_unchanged':True}
(p/'review/visual_repair_record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
