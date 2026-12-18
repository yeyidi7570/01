from pathlib import Path
import json,shutil,datetime,collections
P=Path('/workspace/workbook2019ru4_ocr_work');R=P/'review';T=R/'retained_history';T.mkdir(exist_ok=True)
def cp(a,b):
 b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(a,b)
for f in Path('/workspace/ocr_restore/used_skill').rglob('*'):
 if f.is_file() and '__pycache__' not in f.parts:cp(f,T/'used_skill'/f.relative_to('/workspace/ocr_restore/used_skill'))
for f in P.glob('*.py'):cp(f,T/'current_book_scripts'/f.name)
cp(R/'dependencies.txt',T/'environment_recovery/dependencies.txt')
for f in ['proofreading_kk.txt','dataset_README.md','final_adjudication.json','final_v2_adjudication.json']:
 if (P/f).exists():cp(P/f,T/'current_book_records'/f)
for f in ['differences.json','decisions.completed.json','decisions.refined.json','region_summary.json']:cp(P/'adjudication'/f,T/'adjudication'/f)
for folder in sorted(P.glob('adjudication_*_*')):
 if folder.is_dir():
  for f in folder.iterdir():
   if f.is_file():cp(f,T/'partial_source_adjudication'/folder.name/f.name)
for f in (P/'final').glob('*.json'):cp(f,T/'retained_candidate_final_v1'/f.name)
for f in (P/'original').glob('*_existing.json'):cp(f,T/'retained_native_text'/f.name)
for f in Path('/workspace').glob('workbook2019ru4_*.log'):cp(f,T/'invocation_logs'/f.name)
for name in ['install.log','model_initialization.log','recovery_inventory.json']:cp(Path('/workspace/ocr_restore')/name,T/'environment_recovery'/name)
for f in Path('/workspace/ocr_restore/runtime_helpers').rglob('*.py'):cp(f,T/'runtime_helpers'/f.relative_to('/workspace/ocr_restore/runtime_helpers'))
for f in (P/'inspection').glob('*'):
 if f.is_file():cp(f,T/'inspection'/f.name)
for f in (P/'rebuilt_pages').glob('*.json'):cp(f,T/'rebuilt_page_statistics'/f.name)
for f in (P/'prototype_v1').glob('*'):
 if f.suffix in ['.py','.json']:cp(f,T/'prototype_v1'/f.name)
for f in (P/'adjudication').glob('line_sheet*.png'):cp(f,T/'adjudication'/f.name)
for f in (P/'candidate_v2').glob('*'):
 if f.suffix in ['.py','.json','.jpg']:cp(f,T/'candidate_v2'/f.name)
for f in (P/'candidate_v3').glob('*'):
 if f.suffix in ['.py','.json']:cp(f,T/'candidate_v3'/f.name)
inf=[]
for f in sorted(R.glob('inference_*.json')):
 x=json.loads(f.read_text());inf.append({'record':f.name,'kind':x['page_results'][0]['kind'],'pages':len(x['page_results']),'all_first_attempts_ok':all(len(t['attempts'])==1 and t['attempts'][0]['status']=='ok' for t in x['page_results'])})
x=json.loads((P/'adjudication/differences.json').read_text())['items'];v=json.loads((R/'pdf_validation.json').read_text());unc=[]
for n in range(1,86):
 z=json.loads((P/'final_v2'/f'{n:03}.json').read_text())
 if z.get('uncertainties'):unc.append({'pdf_page_number':n,'items':z['uncertainties']})
ranges=[[1,15],[16,29],[30,43],[44,57],[58,71],[72,85]]
rec={'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'book_id':json.loads((P/'source_profile.json').read_text())['book_id'],'processed_source_pdf_pages':list(range(1,86)),'source_render_scale':2,'source_file_complete_processing':True,'publication_completeness':'All85 supplied pages retained; printed3–83 visually continuous; preliminaries and colophon retained; no supplement invented.','inference':inf,'review':{'round1':{'agents':[f'wb19ru4_a{i}' for i in range(1,7)],'ranges':ranges,'pages':85},'round2':{'fresh_context_agents':[f'wb19ru4_b{i}' for i in range(1,7)],'ranges':ranges,'pages':85,'inputs':'Only source scans, raw OCR and common rules. No round1/final/adjudication.'},'primary_source_pages_directly_inspected':list(range(1,86)),'explicit_adjudication_objects':len(x),'disagreement_counts':dict(collections.Counter(z['kind'] for z in x)),'human_confirmation_status':'not_recorded'},'pdf_validation':{k:v[k] for k in ['pages','bytes','sha256','all_original_page_sizes_preserved','all_pages_rendered','copy_line_mismatches','unexpected_full_page_body_images']},'visual_validation':{'all22_source_and_final_contacts_directly_inspected':True,'local_complex_math_tables_forms_and_illustrations_retained':True,'original_blank_answer_regions_unfilled':True,'multi_line_title_geometry_preserved':True,'grid_lines':'Source cyan and dark lines vectorized where reliable; original local graphics retained for complex content.'},'unresolved_items':unc,'limitations':['Two independent AI visual review rounds and primary AI source adjudication; no named human confirmation recorded.','Complex fractions, superscripts, diagrams, selected tables/forms, labels and a few faint/overlapping source text rows retain localized source graphics and literal searchable text; not fully interpreted two-dimensional mathematics.','Tiny text on banknotes, packaging and publication/contact lines is limited by source resolution; unresolved text not invented.','Font metrics, spacing and scanned paper/grid texture remain approximate.'],'unchanged':['original PDF and full PNGs','raw OCR','both independent review rounds','previous book deliveries','Wiki','Base','KLP']}
rec['active_candidate']=json.loads((R/'active_candidate.json').read_text())
rec['visual_repairs']=json.loads((R/'visual_repair_record.json').read_text())
rec['answer_line_validation']=json.loads((R/'answer_line_validation.json').read_text())
rec['source_geometry_validation']=json.loads((R/'review_geometry_validation.json').read_text())
rec['pdf_validation']['all_fonts_embedded']=all(z['embedded'] for z in v['fonts'])
(R/'completion_record.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');(R/'unresolved_items.json').write_text(json.dumps({'pages':unc,'human_confirmation_status':'not_recorded'},ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'archived_files':sum(f.is_file() for f in T.rglob('*')),'inference':inf,'disagreements':rec['review']['disagreement_counts'],'pages_with_notes':len(unc)},ensure_ascii=False))
