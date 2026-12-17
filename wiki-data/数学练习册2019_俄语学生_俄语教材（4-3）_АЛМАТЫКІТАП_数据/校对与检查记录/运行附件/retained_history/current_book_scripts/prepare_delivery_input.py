from pathlib import Path
import json,hashlib
p=Path('/workspace/workbook2019ru3_ocr_work');w=p/'delivery_input';w.mkdir(exist_ok=False)
for name in ['source_profile.json','pages_profile.json','original','raw','layout','round1','round2','review']:(w/name).symlink_to(p/name)
(w/'final').symlink_to(p/'final_v2')
changed=[]
for n in range(1,94):
 a=json.loads((p/'final'/f'{n:03}.json').read_text());b=json.loads((p/'final_v2'/f'{n:03}.json').read_text())
 if a!=b:changed.append(n)
 # Metadata adjudication path changes may affect every page. Check literal lines instead.
 for l in b['lines']:
  if l['id']=='4' and n==65:assert l['text']=='1. Реши задачу.'
assert all(json.loads((p/'final'/f'{n:03}.json').read_text())['lines']==json.loads((p/'final_v2'/f'{n:03}.json').read_text())['lines'] for n in range(1,94) if n!=65)
r={'active_final':'final_v2','previous_candidate':'final','text_or_line_structure_changed_pages':[65],'revision_decisions':'adjudication/decisions.completed.v2.json','export_compatibility_view':'delivery_input/final -> ../final_v2','original_source_and_review_rounds_unchanged':True};(p/'review/selected_final_revision.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
