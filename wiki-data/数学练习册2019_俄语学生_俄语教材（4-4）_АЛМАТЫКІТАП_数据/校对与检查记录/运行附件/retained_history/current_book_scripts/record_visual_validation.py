from pathlib import Path
import hashlib,json,datetime
p=Path('/workspace/workbook2019ru4_ocr_work');sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest();changed=[]
for f in sorted((p/'inspection').glob('final_*.jpg')):
 if sha(f)!=sha(p/'candidate_v2'/f.name):changed.append(f.name)
assert changed==['final_021.jpg','final_053.jpg','final_077.jpg'],changed
r={'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewer_type':'AI','source_pages_directly_viewed':list(range(1,86)),'initial_rebuilt_pages_directly_viewed':list(range(1,86)),'repaired_pages_directly_viewed':[24,53,77],'unchanged_contact_sheets_verified_identical':19,'changed_contact_sheets':changed,'all_pages_covered_by_primary_visual_inspection':True,'blank_answer_regions':'Unfilled; original grid-only PDF82–84 retained.','human_confirmation_status':'not_recorded','pdf_sha256':json.loads((p/'review/pdf_validation.json').read_text())['sha256'],'contacts':[{'file':f.name,'sha256':sha(f)} for f in sorted((p/'inspection').glob('final_*.jpg'))]}
(p/'review/visual_validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print('85 pages visually inspected; 3 repaired pages rechecked; 19 unchanged sheets byte-identical.')
