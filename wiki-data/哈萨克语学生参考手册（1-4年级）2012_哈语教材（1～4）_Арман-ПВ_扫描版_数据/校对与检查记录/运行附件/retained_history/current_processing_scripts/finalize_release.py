from pathlib import Path
import json,hashlib,shutil,os,sys
sys.path.append('/workspace/ocr_work/venv/lib/python3.12/site-packages')
import fitz
P=Path('/workspace/kazakh_reference2012_work');R=Path('/workspace/kazakh_reference2012_release')
q=json.loads((P/'source_profile.json').read_text());pdf=Path('/workspace/output')/(q['book']+'_OCR.pdf');d=fitz.open(pdf)
r=json.loads((P/'review/pdf_validation.json').read_text());r.update(pdf_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),pdf_bytes=pdf.stat().st_size,latest_render_contact_sheets_visually_reviewed=list(range(1,77)),visual_review_is_AI_not_human=True)
search={}
for c in 'ӘҒҚҢӨҰҮҺІ':
 hits=[i+1 for i,p in enumerate(d) if p.search_for(c)]
 assert hits,c
 search[c]=hits
r['kazakh_character_search_pages']=search
assert hashlib.sha256(Path(q['source_pdf_path']).read_bytes()).hexdigest()==q['sha256']
for p in P.joinpath('original').glob('*.png'):assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((R/'original'/p.name).read_bytes()).digest()
(P/'review/pdf_validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
h=P/'review/retained_history';h.mkdir(exist_ok=True)
for src,name in [(P/'adjudication/differences.json','differences.json'),(P/'adjudication/decisions.completed.json','decisions.initial.json'),(P/'adjudication/decisions.completed.v2.json','decisions.active_v2.json'),(P/'final_adjudication.json','adjudication.initial.json'),(P/'final_v2_adjudication.json','adjudication.active_v2.json')]:shutil.copy2(src,h/name)
s=h/'current_processing_scripts';s.mkdir(exist_ok=True)
for n in ['render_book.py','finish_pdf.py','make_diff_sheets.py','complete_decisions.py','export_linked.py','finalize_release.py']:
 src=P/n
 if src.exists():shutil.copy2(src,s/n)
for n in ['ocr.py','review.py','ocr_worker.py']:
 src=Path('/workspace/github-delivery-01/.agents/skills/textbook-ocr/scripts')/n
 if src.exists():shutil.copy2(src,s/n)
for src,n in [('/workspace/math2023p2_work/rebuild.py','geometry_rebuild.py'),('/workspace/ocr_work/rebuild.py','base_rebuild.py')]:shutil.copy2(src,s/n)
assert not (R/'review').exists()
shutil.copytree(P/'review',R/'review',copy_function=os.link)
print('SOURCE_UNCHANGED; SEARCH_ALL_9_PASSED; REVIEW_ARCHIVED',r['pdf_sha256'])
