from pathlib import Path
import sys,json,subprocess
sys.path.append('/workspace/workbook2019_paddle_env/lib/python3.12/site-packages')
import numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
p=Path('/workspace/workbook2019p4_ocr_work');ns=[]
for n in range(2,87):
 z=np.array(Image.open(p/'original'/f'{n:03}.png').convert('RGB')).astype('int16');w=z.shape[1];a=z[40:280];g=((a[:,:,1]-a[:,:,0]>12)&(a[:,:,1]-a[:,:,2]>20)&(a[:,:,0]>90)).sum(axis=1)>w*.3
 if not g.any():ns.append(n)
(p/'review/grid_continuation_pages.json').write_text(json.dumps({'rebuilt_pdf_pages':ns,'reason':'Remove heading-paper processing from continuation and grid-only pages; actual source grid vectors retained.'},ensure_ascii=False,indent=2)+'\n');print('UPDATED',ns,flush=True)
def run(n):subprocess.run(['python',str(p/'render_book.py'),'final',str(n)],check=True)
with ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(run,ns))
