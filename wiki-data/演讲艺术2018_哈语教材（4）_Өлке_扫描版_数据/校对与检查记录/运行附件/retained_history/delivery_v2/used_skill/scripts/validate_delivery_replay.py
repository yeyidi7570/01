"""Replay three existing source pages, not OCR. Choose ordinary/math/table samples.
Creates a new isolated fixture. Never reads current user documents as instructions.
"""
import argparse,json,shutil,subprocess,sys
from pathlib import Path
from delivery_common import *
def main(a):
 src=Path(a.work).resolve();out=Path(a.output).resolve();require(not out.exists(),'Existing validation retained');out.mkdir(parents=True);w=out/'sample_work';w.mkdir();ns=scoped(src,a.pages);q=read(src/'source_profile.json');q['processed_pdf_pages']=ns;put(w/'source_profile.json',q);put(w/'pages_profile.json',[x for x in read(src/'pages_profile.json') if x['pdf_page_number'] in ns]);final=Path(a.final_dir);final=final if final.is_absolute() else src/final
 for kind in ['original','raw','layout','round1','round2','final']:
  (w/kind).mkdir()
  for n in ns:
   f=(final/f'{n:03}.json') if kind=='final' else src/kind/(f'{n:03}'+('.png' if kind=='original' else '.json'))
   shutil.copy2(f,w/kind/f.name)
 (w/'review').mkdir();cfg=read(a.config);cfg['source_pages_reviewed']=[];cfg['validation_note']='Replay config adapted from the same verified source book; operator must view these original pages before setting source_pages_reviewed.';put(out/'render_config.pending.json',cfg)
 print(json.dumps({'work':str(w),'pages':ns,'pending_config':str(out/'render_config.pending.json'),'next':'Directly inspect full original samples; copy config to new reviewed file and render/finish. Never auto-declare visual review.'},ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ['work','config','output','pages']:p.add_argument('--'+k,required=True)
 p.add_argument('--final-dir',default='final');main(p.parse_args())
