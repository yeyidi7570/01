from pathlib import Path
import json,shutil,subprocess,concurrent.futures
P=Path('/workspace/digital_literacy_work');changes=json.loads((P/'review/badge_visual_repair.json').read_text())['pages'];pages=list(map(int,changes));old=P/'rebuilt_before_badge_repair';old.mkdir(exist_ok=True)
for n in pages:
 for ext in ['pdf','json']:shutil.copy2(P/'rebuilt_pages'/f'{n:03}.{ext}',old/f'{n:03}.{ext}')
def run(args,log):
 with open(P/'review'/log,'w') as f:subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,check=True)
with concurrent.futures.ThreadPoolExecutor(2) as ex:
 fs=[ex.submit(run,['python',str(P/'render_book.py'),'final',*map(str,pages[i::2])],f'badge_render_{i}.log') for i in range(2)]
 for f in fs:f.result()
out=Path('/workspace/output/数字素养 四年级 2024 OCR（哈语）_高有孚_OCR.pdf');shutil.move(out,P/'rebuilt_before_badge_repair'/'merged.pdf')
run(['python',str(P/'finish_pdf.py')],'finish_badge_revision.log')
run(['python',str(P/'export_data.py')],'export_data_badge_revision.log')
print('COMPLETE',flush=True)
