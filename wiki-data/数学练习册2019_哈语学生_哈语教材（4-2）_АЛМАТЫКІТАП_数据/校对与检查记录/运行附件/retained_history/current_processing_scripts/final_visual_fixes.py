from pathlib import Path
import json,shutil,hashlib
p=Path('/workspace/workbook2019p2_ocr_work');v=p/'candidate_before_final_form_checks';v.mkdir()
q=json.loads((p/'source_profile.json').read_text());pdf=Path('/workspace/output')/(q['book']+'_OCR.pdf');shutil.move(str(pdf),v/pdf.name);shutil.move(str(p/'review/pdf_validation.json'),v/'pdf_validation.json');shutil.move(str(p/'review/data_check.json'),v/'data_check.json')
(v/'unchanged_page_render_hashes.json').write_text(json.dumps({str(n):hashlib.sha256((p/'rendered'/f'{n:03}.png').read_bytes()).hexdigest() for n in range(1,86) if n not in [58,66,70]},indent=2))
# Source circles were directly inspected; these are empty answer selectors, never selected.
cs={'58':[[117.5,727.5,20.2],[120.5,681.5,20.4],[118.5,634.5,20.2],[121.5,586.5,19.6]],'66':[[117.5,786.5,21],[116.5,847.5,22.4],[118.5,727.5,21.6],[119.5,666.5,21.4]],'70':[[80.5,604.5,22.4],[82.5,522.5,21.3],[85.5,371.5,21.7],[83.5,442.5,21.3]]}
(p/'review/empty_selector_circles.json').write_text(json.dumps(cs,indent=2)+'\n')
f=p/'review/source_graphics_selected.json';g=json.loads(f.read_text());g['70']=[[125,150,770,230]];f.write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
s=(p/'render_book.py').read_text().replace(" tiles=[]\n", " circles=json.loads((P/'review/empty_selector_circles.json').read_text()).get(str(n),[])\n for cx,cy,rr in circles:bg[max(0,int(cy-rr-3)):min(h,int(cy+rr+4)),max(0,int(cx-rr-3)):min(w,int(cx+rr+4))]=255\n tiles=[]\n")
s=s.replace(" spans=[]\n", " for cx,cy,rr in circles:page.draw_circle(fitz.Point(cx,cy),rr,color=(.35,.35,.35),width=1.1,fill=None)\n spans=[]\n")
(p/'render_book.py').write_text(s)
d=json.loads((p/'adjudication/decisions.completed.json').read_text());d['extra_line_corrections']['L070:3']={'text':'2, 5, 11, 23, ... , ... , ...','bbox':[200,170,510,213],'reason':'主AI放大原图确认完整数列与三组省略号；原OCR框仅覆盖前四项，扩展最终来源框，不改raw。局部框图保留原样避免字号压缩。'}
d['notes'].append('Final visual source check: correct sequence geometry on PDF70, restore 12 empty selector circles as vector paths on PDF58/66/70, preserve PDF47 blank-step form locally. All old candidates retained.')
(p/'adjudication/decisions.final.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
shutil.move(str(p/'final'),p/'final_before_sequence_geometry');shutil.move(str(p/'final_adjudication.json'),p/'final_before_sequence_geometry_adjudication.json')
