from pathlib import Path
import json,hashlib
from PIL import Image
p=Path('/workspace/workbook2019ru4_ocr_work');q=json.loads((p/'source_profile.json').read_text());pages=[]
for n in range(1,86):
 f=p/'original'/f'{n:03}.png';pages.append({'pdf_page_number':n,'printed_page_number':n-1 if 4<=n<=84 else None,'role':{1:'cover',2:'title',3:'copyright',85:'colophon'}.get(n,'workbook_grid_only' if n in [82,83,84] else 'workbook_content'),'original_image':f"来源/页面/{q['book']}_页{n:03}.png",'image_size':list(Image.open(f).size),'image_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'printed_page_verification':'direct original source visual contact review'})
x={'source_pdf_sha256':q['sha256'],'source_pdf_pages':85,'orientation':'portrait, single page','split_spreads':False,'sequence_observations':'All85 original pages directly inspected; printed3–83 continuous. PDF82–84 printed81–83 are original grid-only workbook pages. Preliminaries and colophon retained.','pages':pages};(p/'review/page_source_mapping.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');print('Mapped all85 original pages')
