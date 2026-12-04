"""Export existing project OCR contract using byte-identical hardlinks on this disk.
No data shape, source content, or existing destination is overwritten.
"""
import sys,os,argparse,shutil
from pathlib import Path
sys.path.insert(0,'/workspace/github-delivery-01/.agents/skills/textbook-ocr/scripts')
import ocr

def linked(src,dst):
 src,dst=Path(src),Path(dst);dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():
  if ocr.sha(src)!=ocr.sha(dst):raise FileExistsError(dst)
  return
 try:os.link(src,dst)
 except OSError as e:
  if e.errno!=18:raise
  shutil.copy2(src,dst)
ocr.copy=linked
p=argparse.ArgumentParser();p.add_argument('--work',required=True);p.add_argument('--output',required=True);a=p.parse_args();ocr.export(a)
