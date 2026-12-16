from pathlib import Path
import json,shutil,hashlib,datetime,subprocess
p=Path('/workspace/workbook2019_ocr_work'); r=Path('/workspace/workbook2019_ocr_restore')
def put(f,o): f.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
v=json.loads((p/'review/pdf_validation.json').read_text())
v['visual_review']={'reviewer':'primary AI agent','human_confirmation':False,'original_pages_viewed':list(range(1,87)),'rebuilt_rendered_pages_viewed':list(range(1,87)),'method':'22 source contact sheets; 22 final rendered contact sheets; 138 line-difference crops and 31 regional proposals; enlarged ambiguous source areas','material_layout_errors_observed_in_final':[],'limitations':['Approximate font metrics and some residual scan texture','Complex arithmetic, small labels and rotated headings retain local source graphics with literal searchable text','Unreadable microprint is not confirmed']}
put(p/'review/pdf_validation.json',v)
h=p/'review/retained_history';h.mkdir(exist_ok=True)
files=[p/x for x in ['render_book.py','finish_pdf.py','complete_decisions.py','make_diff_sheets.py','adjudication/differences.json','adjudication/decisions.completed.json','adjudication/region_summary.json','final_adjudication.json','archive_delivery.py']]
files += [r/x for x in ['init_models.py','install.log','models.log','prepare.log','proofreading_kk.txt']]
files += list((r/'history').rglob('*.py'))
s=r/'01_ocr_skill/files/github-delivery-01/.agents/skills/textbook-ocr'
for f in files:
 target=h/('current_processing_scripts' if f.is_relative_to(p) else 'restored_evidence')/f.relative_to(p if f.is_relative_to(p) else r)
 target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target)
shutil.copytree(s,h/'ocr_skill',dirs_exist_ok=True)
print('Retained',len(list(h.rglob('*'))),'entries; visual review recorded')
