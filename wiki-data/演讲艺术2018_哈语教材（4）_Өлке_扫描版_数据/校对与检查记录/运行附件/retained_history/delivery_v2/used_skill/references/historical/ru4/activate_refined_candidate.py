from pathlib import Path
import json,shutil
p=Path('/workspace/workbook2019ru4_ocr_work');changed=[]
for n in range(1,86):
 if (p/'final'/f'{n:03}.json').read_bytes()!=(p/'final_v2'/f'{n:03}.json').read_bytes():changed.append(n)
assert changed==[37],changed
view=p/'active_export_view';view.mkdir(exist_ok=True)
for k in ['original','raw','layout','round1','round2','review','source_profile.json','pages_profile.json']:
 q=view/k
 if not q.exists():q.symlink_to(p/k,target_is_directory=(p/k).is_dir())
if not (view/'final').exists():(view/'final').symlink_to(p/'final_v2',target_is_directory=True)
record={'active_final_directory':'final_v2','retained_previous_directory':'final','changed_pages':changed,'change':'Removed unconfirmed stylized packaging word сладкий on PDF37; retained source image and review issue. No raw or independent review modified.','export_compatibility_view':str(view),'rebuilt_pages_need_refresh':changed}
(p/'review/active_candidate.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
for name in ['finish_pdf.py','archive_evidence.py','check_review_geometry.py']:
 f=p/name;s=f.read_text();s=s.replace("P/'final'/", "P/'final_v2'/").replace("p/'final'/", "p/'final_v2'/");f.write_text(s)
f=p/'archive_evidence.py';s=f.read_text().replace("['differences.json','decisions.completed.json','region_summary.json']", "['differences.json','decisions.completed.json','decisions.refined.json','region_summary.json']").replace("'final_adjudication.json']", "'final_adjudication.json','final_v2_adjudication.json']")
s=s.replace("for f in (P/'original').glob('*_existing.json')", "for f in (P/'final').glob('*.json'):cp(f,T/'retained_candidate_final_v1'/f.name)\nfor f in (P/'original').glob('*_existing.json')");f.write_text(s)
print(record)
