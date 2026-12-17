from pathlib import Path
import json,shutil
p=Path('/workspace/workbook2019ru3_ocr_work');v=p/'candidate_v1';v.mkdir(exist_ok=False)
for f in [p/'render_book.py',p/'finish_pdf.py',p/'review/pdf_validation.json',p/'review/final_data_validation.json',p/'review/exact_faint_text_crops.json']:shutil.copy2(f,v/f.name)
q=json.loads((p/'review/pdf_validation.json').read_text());shutil.move(q['pdf_path'],v/Path(q['pdf_path']).name)
for n in [14,31,33,38,43,65]:
 for ext in ['pdf','json']:shutil.copy2(p/'rebuilt_pages'/f'{n:03}.{ext}',v/f'{n:03}.{ext}')
 start=(n-1)//4*4+1;f=p/'inspection'/f'final_{start:03}.jpg';shutil.copy2(f,v/f.name)
d=json.loads((p/'adjudication/decisions.completed.json').read_text());r=d['decisions']['R065:math_regions']['regions'][0];r['source_line_ids'].remove('4');r['reason']='Primary source render review: region contains fractional task paragraph, not preceding heading raw4. Restore raw4 independently; original source and both rounds unchanged.';d['notes'].append('Post-render revision restores page65 heading incorrectly listed in fractional region source IDs. Separate final_v2 preserves original final candidate.');(p/'adjudication/decisions.completed.v2.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
x={'regions':{'31':[[88,64,910,246],[80,520,905,662]],'33':[[84,654,888,839]]},'reason':'Direct source/render comparison: preserve justified paragraph rows and blank true/false table including faint border lines; actual Unicode text still embedded.'};(p/'review/exact_faint_text_crops.json').write_text(json.dumps(x,indent=2)+'\n')
lines={'14':[[44,213,837,223],[43,303,837,312],[42,392,836,402],[41,481,836,492]],'38':[[46,293,209,290],[450,320,614,317]],'43':[[343,657,552,661],[85,719,396,723],[393,755,554,757],[475,788,555,790],[360,850,555,853]]};(p/'review/source_answer_lines.json').write_text(json.dumps({'lines':lines,'reason':'Primary directly inspected original full pages and measured printed blank underlines; no answer content added.'},indent=2)+'\n')
f=p/'render_book.py';s=f.read_text().replace(" for cx,cy,rr in circles:page.draw_circle", " for ax,ay,bx,by in json.loads((P/'review/source_answer_lines.json').read_text())['lines'].get(str(n),[]):page.draw_line((ax,ay),(bx,by),color=(.40,.40,.40),width=1.1)\n for cx,cy,rr in circles:page.draw_circle");f.write_text(s)
f=p/'finish_pdf.py';s=f.read_text().replace("P/'final'", "P/'final_v2'");f.write_text(s)
print('Retained first candidate; explicit separate revision prepared')
