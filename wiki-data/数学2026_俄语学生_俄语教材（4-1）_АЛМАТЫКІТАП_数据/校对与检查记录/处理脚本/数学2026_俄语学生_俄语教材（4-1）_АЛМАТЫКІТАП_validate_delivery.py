"""Re-run read-only validation, then write only this new book's validation/checksum records."""
from pathlib import Path
import json, hashlib, subprocess, datetime
import fitz, jsonschema
from PIL import Image
P=Path('/workspace/mathru2026p1_work');R=Path('/workspace/github-delivery-01')
B='数学2026_俄语学生_俄语教材（4-1）_АЛМАТЫКІТАП';T=R/'wiki-data'/(B+'_数据')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
w=read(T/(B+'_Wiki.json'));jsonschema.validate(w,read(R/'wiki-data/wiki.schema.json'))
assert len(w['pages'])==172 and w['language']=='ru-Cyrl'
tags={'raw':'原始OCR','final':'最终校对','round1':'第一轮校对','round2':'第二轮校对','layout':'版面分析'}
for kind,tag in tags.items():
 bundle=read(T/(B+'_'+tag+'.json'));assert len(bundle['pages'])==172
 for n,obj in enumerate(bundle['pages'],1):
  assert obj==read(P/kind/f'{n:03}.json'),(kind,n,'bundle content changed')
  assert obj==read(T/'逐页数据'/tag/(B+f'_页{n:03}_'+tag+'.json'))
for n,page in enumerate(w['pages'],1):
 assert page['pdf_page_number']==n
 im=T/page['image'];assert Image.open(im).size==(1444,2040)
 assert sha(im)==sha(P/'original'/f'{n:03}.png')
 raw=read(P/'raw'/f'{n:03}.json');final=read(P/'final'/f'{n:03}.json')
 assert {l['id'] for l in raw['lines']}<={l['id'] for l in final['lines']}
 assert len(final['lines'])==len(page['lines'])
 fm={l['id']:l for l in final['lines']}
 for l in page['lines']:assert l['text']==fm[l['source_line_id']]['text']
 for l in final['lines']:
  x0,y0,x1,y1=l['bbox'];assert 0<=x0<=x1<=1444 and 0<=y0<=y1<=2040
 for r in ['round1','round2']:assert read(P/r/f'{n:03}.json')['review']['source_images_directly_viewed'] is True
for a in w['assets']:assert (T/a['path']).is_file(),a['path']
assert sha(T/w['source_pdf']['path'])=='5a7826773437361ce792652fe26901d2ca0cdef69aa578250e1f78339bde8e43'
pdf=R/(B+'_OCR.pdf');assert sha(pdf)==sha(Path('/workspace/output')/pdf.name)
assert (T/w['corrected_pdf']['path']).resolve()==pdf
assert sha(pdf)==w['corrected_pdf']['sha256']
source=fitz.open(T/w['source_pdf']['path']);out=fitz.open(pdf)
assert len(source)==len(out)==172
for a,b in zip(source,out):assert a.rect==b.rect and a.rotation==b.rotation
old=json.loads(subprocess.check_output(['git','show','e9716f9aee7d3cf7143acde663cf78b8d4dc4980:wiki-data/catalog.json'],cwd=R))
new=read(R/'wiki-data/catalog.json');assert len(new['books'])==len(old['books'])+1
for a in old['books']:assert a==next(b for b in new['books'] if b['book_id']==a['book_id'])
fields=w['pages'][169]['form_fields'];assert len(fields)==18 and all(f['value'] is None for f in fields)
v=read(P/'validation.json');assert v['copy_line_mismatches']==[] and v['full_page_body_images']==[]
assert all(f['embedded'] for f in v['fonts'])
assert all((P/'rendered'/f'{n:03}.png').is_file() for n in range(1,173))
assert len(read(P/'review/process_completion.json')['rebuilt_pdf_visual_review_pages'])==172
assert sum(p['visible_text_spans']>0 for p in v['page_statistics'])==168
report={'validated_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'book_id':w['book_id'],'pages':172,'schema_valid':True,'five_bundles_and_per_page_files_match_original_work':True,'original_full_page_pngs_byte_identical':True,'all_original_line_ids_retained':True,'coordinates_in_bounds':True,'two_independent_visual_rounds_present':True,'all_asset_paths_exist':True,'source_pdf_sha256_verified':True,'corrected_pdf_sha256_verified':True,'source_page_dimensions_preserved':True,'existing_catalog_entries_unchanged':True,'blank_form_values':18,'assets':len(w['assets']),'active_final_lines':w['validation']['active_final_lines'],'pdf_copy_line_mismatches':0,'visible_text_body_pages':168,'embedded_fonts':True,'rebuilt_pdf_pages_rendered_and_visually_compared':172,'human_teacher_approval':False,'limits':v['limits']}
q=T/'校对与检查记录';(q/(B+'_交付验证.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
files=[]
for f in sorted(T.rglob('*')):
 if f.is_file() and f.name!=B+'_checksums.json':files.append({'path':f.relative_to(T).as_posix(),'bytes':f.stat().st_size,'sha256':sha(f)})
(T/(B+'_checksums.json')).write_text(json.dumps({'algorithm':'sha256','files':files},ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False));print('FILES',len(files)+1,'BYTES',sum(f['bytes'] for f in files))
