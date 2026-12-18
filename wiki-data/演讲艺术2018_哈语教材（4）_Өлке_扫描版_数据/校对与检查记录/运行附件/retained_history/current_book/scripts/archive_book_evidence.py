from pathlib import Path
import json,shutil,hashlib,datetime,collections
p=Path('/workspace/speech2018_ocr_work');run=Path('/workspace/speech2018_render_v4');r=p/'review';hist=r/'retained_history/current_book';hist.mkdir(parents=True,exist_ok=False)
def cp(src,dst):dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
for f in p.glob('*.py'):cp(f,hist/'scripts'/f.name)
for f in p.glob('render_config*.json'):cp(f,hist/'render_configs'/f.name)
for name in ['proofreading_kk.txt','dataset_README.md','final_adjudication.json']:
 if (p/name).exists():cp(p/name,hist/'records'/name)
for folder in [p/'adjudication',*sorted(p.glob('adjudication_*_*'))]:
 for f in folder.iterdir():
  if f.is_file():cp(f,hist/'source_adjudication'/folder.name/f.name)
for f in (p/'original').glob('*_existing.json'):cp(f,hist/'retained_native_text'/f.name)
for f in Path('/workspace').glob('speech2018_*.log'):cp(f,hist/'logs'/f.name)
for f in (p/'inspection').iterdir():
 if f.is_file():cp(f,hist/'source_visual_inspection'/f.name)
for label,folder in [('prototype_v1',Path('/workspace/speech2018_render_v1')),('prototype_v2',Path('/workspace/speech2018_render_v2'))]:
 for f in folder.glob('*'):
  if f.is_file() and f.suffix in ['.json','.jpg','.png']:cp(f,hist/label/f.name)
q=json.loads((p/'source_profile.json').read_text());mapping=json.loads((r/'page_source_mapping.json').read_text());assert hashlib.sha256(Path(q['source_pdf_path']).read_bytes()).hexdigest()==q['sha256']
assert all(hashlib.sha256((p/'original'/f"{x['pdf_page_number']:03}.png").read_bytes()).hexdigest()==x['image_sha256'] for x in mapping['pages'])
inf=[]
for f in sorted(r.glob('inference_*.json')):
 x=json.loads(f.read_text());inf.append({'record':f.name,'pages':len(x['page_results']),'kind':x['page_results'][0]['kind'],'all_first_attempts_ok':all(len(z['attempts'])==1 and z['attempts'][0]['status']=='ok' for z in x['page_results'])})
for stage in ['round1','round2']:
 for n in range(1,85):
  z=json.loads((p/stage/f'{n:03}.json').read_text());assert z['review']['reviewer_type']=='AI' and z['review']['source_images_directly_viewed']
unc=[{'pdf_page_number':n,'items':json.loads((p/'final'/f'{n:03}.json').read_text()).get('uncertainties',[])} for n in range(1,85)];unc=[z for z in unc if z['items']]
v=json.loads((run/'visual_validation.json').read_text());assert v['source_pages_directly_viewed']==list(range(1,85)) and v['rebuilt_pages_directly_viewed']==list(range(1,85))
items=json.loads((p/'adjudication/differences.json').read_text())['items'];report={'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'book_id':q['book_id'],'source_pdf_sha256':q['sha256'],'processed_pdf_pages':list(range(1,85)),'full_book':True,'source_images':84,'all_source_hashes_unchanged':True,'inference':inf,'review':{'round1_agents':[f'sp18_a{i}' for i in range(1,7)],'round2_fresh_context_agents':[f'sp18_b{i}' for i in range(1,7)],'ranges':[[1,14],[15,28],[29,42],[43,56],[57,70],[71,84]],'second_round_inputs':'Only source scans, raw and common rules, no round1/final/graphic/style choices.','primary_source_pages_directly_viewed':list(range(1,85)),'adjudication_objects':len(items),'counts':dict(collections.Counter(z['kind'] for z in items)),'human_confirmation_status':'not_recorded','task_message_note':'Initial A1 task accidentally included stray non-Kazakh technical tokens; promptly restated in Kazakh. Book text and proofreading results remain Kazakh.'},'blank_source_pdf_pages':[2,83],'unchanged':['source PDF and complete source PNGs','raw OCR','both independent review proposals','existing books','Wiki','catalog','Base','KLP'],'unresolved':unc,'limitations':['Font metrics and paper texture approximated; not human teacher verification.','Original visual voice/grammar marks and merged/rotated diagram contents remain graphics with searchable literal transcriptions.','Occluded/small advertising-cover text not completed by inference.'],'visual_report':'Actual final run visual_validation.json retained in delivery runtime evidence.'}
(r/'completion_record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');(r/'unresolved_items.json').write_text(json.dumps({'pages':unc,'human_confirmation_status':'not_recorded'},ensure_ascii=False,indent=2)+'\n');print({'archived_files':sum(f.is_file() for f in hist.rglob('*')),'pages_with_unresolved_items':len(unc),'all_source_hashes_unchanged':True})
