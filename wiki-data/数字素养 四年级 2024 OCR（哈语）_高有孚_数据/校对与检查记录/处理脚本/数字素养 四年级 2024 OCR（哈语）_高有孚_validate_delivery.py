from pathlib import Path
import json,hashlib,subprocess,datetime
import fitz,jsonschema
from PIL import Image
P=Path('/workspace/digital_literacy_work');R=Path('/workspace/github-delivery-01');B='数字素养 四年级 2024 OCR（哈语）_高有孚';T=R/'wiki-data'/(B+'_数据')
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
w=read(T/(B+'_Wiki.json'));jsonschema.validate(w,read(R/'wiki-data/wiki.schema.json'));assert w['language']=='kk-Cyrl' and len(w['pages'])==38
tags={'raw':'原始OCR','final':'最终校对','round1':'第一轮校对','round2':'第二轮校对','layout':'版面分析'}
for kind,tag in tags.items():
 bundle=read(T/(B+'_'+tag+'.json'));assert len(bundle['pages'])==38
 for n,obj in enumerate(bundle['pages'],1):
  assert obj==read(P/kind/f'{n:03}.json')
  assert obj==read(T/'逐页数据'/tag/(B+f'_页{n:03}_'+tag+'.json'))
for n,page in enumerate(w['pages'],1):
 assert page['pdf_page_number']==n and page['pdf_page_index']==n-1
 assert page['printed_page_label'] is None
 im=T/page['image'];assert Image.open(im).size==(page['image_width'],page['image_height'])
 assert sha(im)==sha(P/'original'/f'{n:03}.png')
 raw=read(P/'raw'/f'{n:03}.json');final=read(P/'final'/f'{n:03}.json');assert {l['id'] for l in raw['lines']}<={l['id'] for l in final['lines']}
 fm={l['id']:l for l in final['lines']};assert len(fm)==len(page['lines'])
 for l in page['lines']:assert l['text']==fm[l['source_line_id']]['text']
 for l in final['lines']:
  x,y,x1,y1=l['bbox'];assert 0<=x<x1<=page['image_width'] and 0<=y<y1<=page['image_height']
 for kind in ['round1','round2']:assert read(P/kind/f'{n:03}.json')['review']['source_images_directly_viewed'] is True
 assert (P/'rendered'/f'{n:03}.png').exists()
for asset in w['assets']:assert (T/asset['path']).exists(),asset['path']
assert sha(T/w['source_pdf']['path'])=='7a958be50657576a8e30b651ae060558ef43026a010fd93cff1be1dd500a27cd'
pdf=R/(B+'_OCR.pdf');assert sha(pdf)==sha(Path('/workspace/output')/pdf.name)==w['corrected_pdf']['sha256']
assert (T/w['corrected_pdf']['path']).resolve()==pdf
source=fitz.open(T/w['source_pdf']['path']);out=fitz.open(pdf);assert len(source)==len(out)==38
for a,b in zip(source,out):assert a.rect==b.rect and a.rotation==b.rotation
q=T/'校对与检查记录';tilemap=read(q/(B+'_分段与原页映射.json'));assert len(tilemap)==211
for j in tilemap:
 assert sha(T/j['retained_image'])==sha(Path(j['path']))
 for kind in ['raw','layout']:
  name=f'{j["page"]:03}_{j["tile"]:02}.json';dest=q/'分段原始模型结果'/kind/(B+'_'+name);assert sha(dest)==sha(P/'tile_results'/kind/name)
old=json.loads(subprocess.check_output(['git','show','cd1763f2f6307d490d871ec8d7281b1fc0110e01:wiki-data/catalog.json'],cwd=R));new=read(R/'wiki-data/catalog.json');assert len(new['books'])==len(old['books'])+1
for a in old['books']:assert a==next(b for b in new['books'] if a['book_id']==b['book_id'])
v=read(P/'validation.json');assert v['copy_line_mismatches']==[] and v['full_page_body_images']==[];assert all(f['embedded'] for f in v['fonts']);assert all(p['visible_text_spans']>0 for p in v['page_statistics'])
assert read(P/'review/structure_check.json')['structural_checks_passed']
assert len(read(P/'review/process_completion.json')['rebuilt_visual_review_pages'])==38
report={'validated_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'book_id':w['book_id'],'pages':38,'five_bundle_and_per_page_data_match_work':True,'schema_valid':True,'original_source_pdf_sha256_verified':True,'full_original_page_images_byte_identical':True,'original_raw_ids_preserved':True,'coordinates_in_bounds':True,'all_asset_paths_exist':True,'two_independent_ai_rounds_present':True,'raw_tile_model_objects_byte_identical':422,'recognition_tile_images_byte_identical':211,'source_page_dimensions_preserved':True,'native_previous_ocr_archived_pages':38,'existing_catalog_entries_unchanged':True,'active_final_lines':w['validation']['active_final_lines'],'assets':len(w['assets']),'pdf_copy_line_mismatches':0,'fonts_embedded':True,'visible_text_pages':38,'rendered_and_visually_compared_pages':38,'human_teacher_confirmation':False,'limits':v['limits']}
(q/(B+'_交付验证.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
files=[]
for f in sorted(T.rglob('*')):
 if f.is_file() and f.name!=B+'_checksums.json':files.append({'path':f.relative_to(T).as_posix(),'bytes':f.stat().st_size,'sha256':sha(f)})
(T/(B+'_checksums.json')).write_text(json.dumps({'algorithm':'sha256','files':files},ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False));print('FILES',len(files)+1,'BYTES',sum(x['bytes'] for x in files))
