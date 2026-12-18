"""Portable entry to the source-reviewed PDF reconstruction used for RU workbooks.
Uses existing final OCR only. This program does not OCR, choose graphics, or certify vision.
"""
import argparse,datetime,json,re,sys
from pathlib import Path
import fitz
from PIL import Image,ImageDraw
from delivery_common import *

def init_config(a):
 w=Path(a.work).resolve();q=read(w/'source_profile.json')
 def existing(name,default):return read(w/'review'/name) if (w/'review'/name).exists() else default
 put(a.output,{'config_version':'textbook-ocr-render/2','book_id':q['book_id'],'source_pdf_sha256':q['sha256'],'source_pages_reviewed':[],
 'source_graphics':existing('source_graphics_selected.json',{}),'exact_text_crops':existing('exact_faint_text_crops.json',{'regions':{}}).get('regions',{}),
 'empty_selector_circles':existing('empty_selector_circles.json',{}),'source_strips':{},'full_page_image_pages':[],
 'font_paths':{},'font_overrides':{},'max_font_size_px':40,
 'notes':['Review every full scan. Fill source_pages_reviewed only after actual inspection.','Source graphic boxes are full-PNG pixels. No boxes, covers, or font roles are inherited from another book.','If retaining faint watermark strips, measure source_strips per book; no automatic deletion of watermark.','Defaults describe the actually used renderer, not a claim that it fits every book without visual adaptation.']})

def setup(a):
 w=Path(a.work).resolve();q=read(w/'source_profile.json');cfg=read(a.config);ns=scoped(w,a.pages);f=Path(a.final_dir)
 if not f.is_absolute():f=w/f
 require(f.is_dir(),'Final OCR directory missing')
 require(cfg['book_id']==q['book_id'] and cfg['source_pdf_sha256']==q['sha256'],'Wrong book/source render config')
 require(set(ns)<=set(cfg.get('source_pages_reviewed',[])),'Source scans must be directly inspected and recorded before rendering')
 for n in ns:
  im=Image.open(w/'original'/f'{n:03}.png');ww,hh=im.size;d=read(f/f'{n:03}.json');require(d['page']==n and (d['width'],d['height'])==(ww,hh),'Final/image mapping mismatch')
  for field in ['source_graphics','exact_text_crops','source_strips']:
   for b in cfg.get(field,{}).get(str(n),[]):require(len(b)==4 and 0<=b[0]<b[2]<=ww and 0<=b[1]<b[3]<=hh,'Invalid source bbox')
  for x,y,r in cfg.get('empty_selector_circles',{}).get(str(n),[]):require(r>0 and r<x<ww-r and r<y<hh-r,'Circle outside page')
 return w,q,cfg,ns,f

def render(a):
 w,q,cfg,ns,f=setup(a);run=Path(a.run_dir).resolve();run.mkdir(parents=True,exist_ok=True)
 plan=run/'render_plan.json';record={'work':str(w),'final_dir':str(f),'config':str(Path(a.config).resolve()),'config_sha256':sha(a.config),'book_id':q['book_id'],'pages':scoped(w),'source_pdf_sha256':q['sha256']}
 if plan.exists():require(read(plan)==record,'Changed render input/config: create a new run directory')
 else:put(plan,record)
 if a.opencv_site_packages:sys.path.append(a.opencv_site_packages)
 import rebuild_engine as engine
 engine.configure(w,f,run,cfg)
 for n in ns:
  target=run/'rebuilt_pages'/f'{n:03}.pdf'
  # Refuse stale per-page reuse even when it is on disk; it must be explicitly retained in another run.
  require(not target.exists() and not target.with_suffix('.json').exists(),'Existing rebuilt page; select only missing pages or create revision')
  engine.build(n,str(f))
  put(target.with_suffix('.input.json'),{'page':n,'source_image_sha256':sha(w/'original'/f'{n:03}.png'),'final_object_sha256':canonical(read(f/f'{n:03}.json')),'render_config_sha256':sha(a.config)})

def finish(a):
 w,q,cfg,ns,f=setup(a);require(ns==scoped(w),'Finish must include every page in the confirmed work scope')
 run=Path(a.run_dir).resolve();plan=read(run/'render_plan.json');require(plan['config_sha256']==sha(a.config),'Config changed; make new render run')
 out=Path(a.output_dir).resolve()/(q['book']+'_OCR.pdf');out.parent.mkdir(parents=True,exist_ok=True);require(not out.exists(),'Never overwrite existing PDF')
 source=fitz.open(q['source_pdf_path']);require(sha(q['source_pdf_path'])==q['sha256'],'Source PDF changed');doc=fitz.open();final_hashes={}
 for n in ns:
  trace=read(run/'rebuilt_pages'/f'{n:03}.input.json');expected={'page':n,'source_image_sha256':sha(w/'original'/f'{n:03}.png'),'final_object_sha256':canonical(read(f/f'{n:03}.json')),'render_config_sha256':sha(a.config)};require(trace==expected,'Stale reconstructed page '+str(n));final_hashes[str(n)]=expected['final_object_sha256']
  part=fitz.open(run/'rebuilt_pages'/f'{n:03}.pdf');page=doc.new_page(width=source[n-1].rect.width,height=source[n-1].rect.height);page.show_pdf_page(page.rect,part,0);part.close()
 doc.set_metadata({'title':q['book'],'subject':'Source-preserved reconstruction; two AI rounds are not human confirmation','keywords':q['language']+', OCR'})
 doc.save(out,deflate=True,garbage=4);doc.close();d=fitz.open(out);bad=[];fonts=[];unexpected=[];texts=[];clean=lambda s:re.sub(r'\s+','',s)
 require(not (run/'pdf_validation.json').exists(),'Existing validation; use a new run')
 (run/'rendered').mkdir(exist_ok=True);(run/'inspection').mkdir(exist_ok=True)
 for i,n in enumerate(ns):
  page=d[i];require(abs(page.rect.width-source[n-1].rect.width)<.001 and abs(page.rect.height-source[n-1].rect.height)<.001,'Page size mismatch');text=page.get_text();texts.append(text)
  for l in read(f/f'{n:03}.json')['lines']:
   if l['text'].strip() and clean(l['text']) not in clean(text):bad.append({'page':n,'id':l['id'],'text':l['text']})
  for font in page.get_fonts(full=True):
   info=d.extract_font(font[0]);require(bool(info[3]),'Unembedded font');fonts.append({'page':n,'name':info[0],'embedded':True})
  for im in page.get_image_info():
   if n not in cfg.get('full_page_image_pages',[]) and fitz.Rect(im['bbox']).get_area()>page.rect.get_area()*.85:unexpected.append({'page':n,'bbox':im['bbox']})
  page.get_pixmap(matrix=fitz.Matrix(1.25,1.25)).save(run/'rendered'/f'{n:03}.png')
 for start in range(0,len(ns),4):
  sheet=Image.new('RGB',(1120,1530),'#dddddd');draw=ImageDraw.Draw(sheet)
  for k,n in enumerate(ns[start:start+4]):
   im=Image.open(run/'rendered'/f'{n:03}.png');im.thumbnail((540,735));x=k%2*560;y=k//2*765;draw.text((x+4,y+2),f'PDF {n}',fill='black');sheet.paste(im,(x,y+22))
  sheet.save(run/'inspection'/f'final_{ns[start]:03}.jpg',quality=90)
 report={'pages':len(ns),'processed_pdf_pages':ns,'full_book':ns==list(range(1,q['pages']+1)),'pdf_path':str(out),'bytes':out.stat().st_size,'sha256':sha(out),'source_pdf_sha256':q['sha256'],'all_original_page_sizes_preserved':True,'all_pages_rendered':True,'fonts':fonts,'copy_line_mismatches':bad,'unexpected_full_page_body_images':unexpected,'final_page_object_sha256':final_hashes,'source_image_sha256':{str(n):sha(w/'original'/f'{n:03}.png') for n in ns},'render_config_sha256':sha(a.config),'russian_and_kazakh_character_counts':{c:sum(t.count(c) for t in texts) for c in 'ӘҒҚҢӨҰҮҺІәғқңөұүһіЁёЙйЪъЫыЭэ'},'textual_accuracy_not_proven':True,'human_confirmation_status':'not_recorded'}
 put(run/'pdf_validation.json',report);require(not bad and not unexpected,'PDF validation failed; retain candidate and repair in new revision');print(json.dumps({k:report[k] for k in ['pages','bytes','sha256','full_book']},ensure_ascii=False))

def visual(a):
 run=Path(a.run_dir).resolve();r=read(run/'pdf_validation.json');require(sha(r['pdf_path'])==r['sha256'],'PDF changed after program checks')
 ns=r['processed_pdf_pages'];require(not r['copy_line_mismatches'] and not r['unexpected_full_page_body_images'],'Program checks failed')
 put(run/'visual_validation.json',{'reviewer':a.reviewer,'reviewer_type':a.reviewer_type,'source_pages_directly_viewed':ns,'rebuilt_pages_directly_viewed':ns,'pdf_sha256':r['sha256'],'notes':a.notes,'recorded_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'human_confirmation_status':'not_recorded' if a.reviewer_type=='AI' else 'explicitly_recorded_by_named_human','warning':'This records the operator declaration after actual viewing; the program does not perform visual adjudication.'})

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
 s=sub.add_parser('init-config');s.add_argument('--work',required=True);s.add_argument('--output',required=True);s.set_defaults(fn=init_config)
 for cmd,fn in [('render',render),('finish',finish)]:
  s=sub.add_parser(cmd)
  for key in ['work','run-dir','config']:s.add_argument('--'+key,required=True)
  s.add_argument('--final-dir',default='final');s.add_argument('--pages',default='all')
  if cmd=='finish':s.add_argument('--output-dir',required=True)
  else:s.add_argument('--opencv-site-packages',help='Reuse existing compatible OpenCV environment; no pip install or automatic environment mutation')
  s.set_defaults(fn=fn)
 s=sub.add_parser('record-visual',help='Only after personally viewing all source and rebuilt pages; never auto-call after finish')
 s.add_argument('--run-dir',required=True);s.add_argument('--reviewer',required=True);s.add_argument('--reviewer-type',choices=['AI','human'],required=True);s.add_argument('--notes',required=True);s.set_defaults(fn=visual)
 a=p.parse_args();a.fn(a)
