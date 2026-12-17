from pathlib import Path
import hashlib,json
p=Path('/workspace/workbook2019ru2_ocr_work');m=json.loads((p/'review/page_source_mapping.json').read_text());q=json.loads((p/'source_profile.json').read_text())
h=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()
assert h(q['source_pdf_path'])==m['source_pdf_sha256']
for r in m['pages']:assert h(p/'original'/f"{r['pdf_page_number']:03}.png")==r['image_sha256']
r={'source_pdf_sha256':m['source_pdf_sha256'],'original_pages_checked':len(m['pages']),'all_original_hashes_unchanged':True,'data_check_warning_resolution':[{'page':16,'line_id':'math_1','status':'retained original chart structure','reason':'Number/newline/letter warning concerns a chart axis: tick values, month labels and axis title. Physical line breaks are intentional; no automatic joining.'}]}
(p/'review/source_integrity_verification.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False))
