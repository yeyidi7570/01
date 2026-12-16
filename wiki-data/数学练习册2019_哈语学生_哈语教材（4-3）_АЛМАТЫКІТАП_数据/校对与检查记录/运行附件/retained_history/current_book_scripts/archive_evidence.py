from pathlib import Path
import json,shutil,hashlib,datetime,collections,fitz
P=Path('/workspace/workbook2019p3_ocr_work');R=P/'review';T=R/'retained_history';T.mkdir(exist_ok=True)
S=Path('/workspace/workbook2019_ocr_restore/01_ocr_skill/files/github-delivery-01/.agents/skills/textbook-ocr')
def copy(src,dest):
 dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
for f in S.rglob('*'):
 if f.is_file() and '__pycache__' not in f.parts:copy(f,T/'used_skill'/f.relative_to(S))
for f in P.glob('*.py'):copy(f,T/'current_book_scripts'/f.name)
for name in ['proofreading_kk.txt','dataset_README.md','final_adjudication.json']:
 copy(P/name,T/'current_book_records'/name)
for name in ['differences.json','decisions.completed.json','region_summary.json']:copy(P/'adjudication'/name,T/'adjudication'/name)
for f in (P/'original').glob('*_existing.json'):copy(f,T/'retained_native_text'/f.name)
for f in Path('/workspace').glob('workbook2019p3_*.log'):copy(f,T/'invocation_logs'/f.name)
H=Path('/workspace/workbook2019_ocr_restore/history')
for name in ['kazakh_reference2012_work/render_book.py','math2023p2_work/rebuild.py']:
 copy(H/name,T/'runtime_helpers'/name)
copy(Path('/workspace/workbook2019p2_ocr_work/render_book.py'),T/'renderer_generation_input/part2_render_book.py')
# Retain source and result visual review evidence, not additional whole PDF candidates.
for f in (P/'inspection').glob('*'):
 if f.is_file():copy(f,T/'inspection'/f.name)
copy(P/'candidate_v1/render_book.py',T/'candidate_v1/render_book.py');copy(P/'candidate_v1/pdf_validation.json',T/'candidate_v1/pdf_validation.json')
for f in (P/'rebuilt_pages').glob('*.json'):copy(f,T/'rebuilt_page_statistics'/f.name)
inf=[]
for f in sorted(R.glob('inference_*.json')):
 x=json.loads(f.read_text());k=x['page_results'][0]['kind'];inf.append({'record':f.name,'kind':k,'pages':len(x['page_results']),'all_first_attempts_ok':all(len(y['attempts'])==1 and y['attempts'][0]['status']=='ok' for y in x['page_results'])})
diffs=json.loads((P/'adjudication/differences.json').read_text())['items'];v=json.loads((R/'pdf_validation.json').read_text());counts=collections.Counter(z['kind'] for z in diffs)
unc=[{'page':n,'items':json.loads((P/'final'/f'{n:03}.json').read_text()).get('uncertainties',[])} for n in range(1,94)];unc=[x for x in unc if x['items']]
chars='ӘҒҚҢӨҰҮҺІәғқңөұүһі';font=fitz.Font(fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');assert all(font.has_glyph(ord(c)) for c in chars)
rec={'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'book_id':json.loads((P/'source_profile.json').read_text())['book_id'],'source_pages':93,'source_render_scale':2,'inference':inf,'review':{'round1':{'agents':6,'ranges':[[1,16],[17,32],[33,48],[49,63],[64,78],[79,93]],'pages':93},'round2':{'fresh_context_agents':6,'ranges':[[1,16],[17,32],[33,48],[49,63],[64,78],[79,93]],'pages':93,'inputs':'source scans and raw OCR, no round1 output'},'primary_pages_directly_inspected':list(range(1,94)),'disagreement_counts':dict(counts),'explicit_adjudication_objects':len(diffs),'adjudication_file':'retained_history/adjudication/decisions.completed.json','human_confirmation_status':'not_recorded'},'pdf_checks':{'pages':93,'page_sizes_preserved':True,'all_pages_rendered':True,'all_final_line_copy_checks_passed':not v['copy_line_mismatches'],'all_fonts_embedded':all(x['embedded'] for x in v['fonts']),'unexpected_full_body_page_images':v['unexpected_full_page_body_images'],'fallback_font_has_all_requested_kazakh_glyphs':True,'character_counts_in_pdf':v['kazakh_character_counts']},'visual_checks':{'primary_inspected_all_24_full_page_contact_sheets':True,'corrected_v1_findings':['PDF5 two-line title overlap: retain exact localized heading source crop with literal text','Cyan teaching-objective backgrounds: remove residual glyph smearing without changing text or source files'],'reinspection':'Updated header sheets PDF1-60 plus full contacts PDF61-93; content below headers unchanged by V2 except reviewed title crop.','source_graphics_are_localized':True,'empty_answers_preserved':True},'unresolved_original_review_notes':unc,'primary_resolution_notes':[{'page':40,'item':'round2 faint watermark uncertainty','resolution':'Primary enlarged footer040.png and read literal first watermark line; original round2 uncertainty retained as history.'}],'limitations':['Two independent AI visual reviews and primary AI adjudication; no teacher/human confirmation.','Complex mathematical layout, graphs, selected tables/forms and labels retained as localized source graphics plus literal searchable text; not a formal equation/table parser.','Original microprint, approximate font and paper/grid texture limit perfect reproduction.','Printed incorrect exercises and unusual wording intentionally preserved.'],'unchanged':['source PDF','full original PNGs','raw OCR','both independent review rounds','past books','Wiki','Base','KLP']}
(R/'completion_record.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n')
(R/'unresolved_items.json').write_text(json.dumps({'original_review_notes':unc,'primary_resolution_notes':rec['primary_resolution_notes'],'human_confirmation_status':'not_recorded'},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'evidence_files':sum(f.is_file() for f in T.rglob('*')),'inference':inf,'disagreements':dict(counts)},ensure_ascii=False))
