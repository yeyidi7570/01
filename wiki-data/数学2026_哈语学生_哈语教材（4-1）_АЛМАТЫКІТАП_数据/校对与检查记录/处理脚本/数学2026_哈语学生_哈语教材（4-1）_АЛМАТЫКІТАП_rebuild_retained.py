"""Rebuild from retained raw OCR, independent reviews and explicit adjudication; no new OCR/proofreading claimed."""
from pathlib import Path
import subprocess,sys
P=Path(__file__).resolve().parent

def call(script,*args):
 subprocess.run([sys.executable,str(P/script),*map(str,args)],check=True)

if __name__=='__main__':
 for folder in ['raw','layout','round1','round2']:
  assert all((P/folder/f'{n:03}.json').is_file() for n in range(1,173)),folder
 call('assemble_final.py')
 jobs=[]
 for j in range(6):
  f=(P/f'batch{j}.log').open('w')
  jobs.append(subprocess.Popen([sys.executable,str(P/'render_book.py'),'final',f'batch{j}',*map(str,range(1+j*29,min(173,1+(j+1)*29)))],stdout=f,stderr=subprocess.STDOUT))
 codes=[p.wait() for p in jobs]
 assert all(c==0 for c in codes),codes
 call('render_book.py','final','repair_colophon',170)
 call('render_book.py','final','repair_characters',61,63,65,68,69,70,76,77,79,80,81,84,85,159)
 call('render_book.py','final','repair_script_identity',70,76,131)
 call('finish_pdf.py')
 call('finalize_blank_rows.py')
