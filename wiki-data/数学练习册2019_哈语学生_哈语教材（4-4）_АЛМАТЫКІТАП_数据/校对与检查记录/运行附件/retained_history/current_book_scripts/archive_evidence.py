from pathlib import Path
import json,shutil,datetime,collections,fitz
P=Path('/workspace/workbook2019p4_ocr_work');R=P/'review';T=R/'retained_history';T.mkdir(exist_ok=True)
S=Path('/workspace/workbook2019_ocr_restore/01_ocr_skill/files/github-delivery-01/.agents/skills/textbook-ocr')
def cp(a,b):
 b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b)
for f in S.rglob('*'):
 if f.is_file() and '__pycache__' not in f.parts:cp(f,T/'used_skill'/f.relative_to(S))
for f in P.glob('*.py'):cp(f,T/'current_book_scripts'/f.name)
for f in ['proofreading_kk.txt','dataset_README.md','final_adjudication.json']:cp(P/f,T/'current_book_records'/f)
for f in ['differences.json','decisions.completed.json','region_summary.json']:cp(P/'adjudication'/f,T/'adjudication'/f)
for f in (P/'original').glob('*_existing.json'):cp(f,T/'retained_native_text'/f.name)
for f in Path('/workspace').glob('workbook2019p4_*.log'):cp(f,T/'invocation_logs'/f.name)
H=Path('/workspace/workbook2019_ocr_restore/history')
for name in ['kazakh_reference2012_work/render_book.py','math2023p2_work/rebuild.py']:cp(H/name,T/'runtime_helpers'/name)
for f in (P/'inspection').glob('*'):
 if f.is_file():cp(f,T/'inspection'/f.name)
for name in ['candidate_v1','candidate_v2','prototype_v1']:
 for f in ['render_book.py','pdf_validation.json']:
  if (P/name/f).exists():cp(P/name/f,T/name/f)
for f in (P/'rebuilt_pages').glob('*.json'):cp(f,T/'rebuilt_page_statistics'/f.name)
inf=[]
for f in sorted(R.glob('inference_*.json')):
 x=json.loads(f.read_text());inf.append({'record':f.name,'kind':x['page_results'][0]['kind'],'pages':len(x['page_results']),'all_first_attempts_ok':all(len(t['attempts'])==1 and t['attempts'][0]['status']=='ok' for t in x['page_results'])})
x=json.loads((P/'adjudication/differences.json').read_text())['items'];v=json.loads((R/'pdf_validation.json').read_text());unc=[]
for n in range(1,88):
 z=json.loads((P/'final'/f'{n:03}.json').read_text())
 if z.get('uncertainties'):unc.append({'pdf_page_number':n,'items':z['uncertainties']})
chars='ӘҒҚҢӨҰҮҺІәғқңөұүһі';font=fitz.Font(fontfile='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');assert all(font.has_glyph(ord(c)) for c in chars)
rec={'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'book_id':json.loads((P/'source_profile.json').read_text())['book_id'],'processed_source_pdf_pages':list(range(1,88)),'source_render_scale':2,'source_file_complete_processing':True,'publication_completeness':'suspected omission of printed41 in user source; not supplied or invented','inference':inf,'review':{'round1':{'agents':['wb19p4_a1','wb19p4_a2','wb19p4_a3','wb19p4_a4','wb19p4_a5','wb19p4_a6'],'ranges':[[1,15],[16,30],[31,45],[46,59],[60,73],[74,87]],'pages':87},'round2':{'fresh_context_agents':['wb19p4_b1','wb19p4_b2','wb19p4_b3','wb19p4_b4','wb19p4_b5','wb19p4_b6'],'ranges':[[1,15],[16,30],[31,45],[46,59],[60,73],[74,87]],'pages':87,'inputs':'Only source scans, raw OCR and common rules, no round1/final/primary decisions.'},'primary_source_pages_directly_inspected':list(range(1,88)),'explicit_adjudication_objects':len(x),'disagreement_counts':dict(collections.Counter(z['kind'] for z in x)),'human_confirmation_status':'not_recorded'},'pdf_validation':{'pages':v['pages'],'bytes':v['bytes'],'sha256':v['sha256'],'all_original_page_sizes_preserved':v['all_original_page_sizes_preserved'],'all_pages_rendered':True,'copy_line_mismatches':v['copy_line_mismatches'],'unexpected_full_body_images':v['unexpected_full_page_body_images'],'all_fonts_embedded':all(z['embedded'] for z in v['fonts']),'fallback_font_supports_all_requested_kazakh_letters':True,'existing_kazakh_characters_copy_checked':v['kazakh_character_counts']},'visual_validation':{'all_22_full_page_contact_sheets_directly_inspected':True,'localized_complex_math_and_form_graphics_preserved':True,'original_blank_answer_regions_unfilled':True,'multi_line_title_geometry_preserved':True,'grid_recovery':'Source cyan contour widths up to16pixels including scan blur retained as centered true PDF vector strokes; heading-paper processing restricted to pages with a real wide green heading. Glyph/art exclusions retained. No grid cells or answers inferred. Old candidates retained locally; no OCR data changed.'},'unresolved_items':unc,'limitations':['Two independent AI review rounds and primary AI source adjudication, not named human/teacher confirmation.','Source appears to omit printed41 between PDF42/43; original87pages retained including blankPDF2/86 and coverPDF1/87.','Complex fractions, superscripts, diagrams, selected tables/forms and labels retain exact localized source graphics plus literal searchable text, not fully structured mathematical interpretation.','Microprint on product packaging, gauges, advertising screens and publication/contact lines limited by source resolution.','Font, spacing and paper/grid texture approximations remain.'],'unchanged':['source PDF and full PNGs','raw OCR','both review rounds','previous book deliveries','Wiki','Base','KLP']}
(R/'completion_record.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');(R/'unresolved_items.json').write_text(json.dumps({'pages':unc,'human_confirmation_status':'not_recorded'},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'archived_evidence_files':sum(f.is_file() for f in T.rglob('*')),'inference':inf,'disagreements':rec['review']['disagreement_counts'],'pages_with_review_notes':len(unc)},ensure_ascii=False))
