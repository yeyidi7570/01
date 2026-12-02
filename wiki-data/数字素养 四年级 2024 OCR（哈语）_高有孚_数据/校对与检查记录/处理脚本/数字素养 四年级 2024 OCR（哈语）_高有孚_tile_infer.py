"""PP-OCRv5 inference for native-resolution long pages; preserve global coordinates."""
import os,json,sys,time
from pathlib import Path
P=Path('/workspace/digital_literacy_work');CACHE='/workspace/ocr_work/cache'
def write(p,o):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.partial');tmp.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n');tmp.replace(p)
def prepare_tiles():
 from PIL import Image
 jobs=[]
 for f in sorted((P/'original').glob('[0-9][0-9][0-9].png')):
  n=int(f.stem);im=Image.open(f);w,h=im.size;starts=list(range(0,max(1,h-240),1560))
  for i,y in enumerate(starts):
   end=min(y+1800,h);top=0 if i==0 else y+120;bottom=h if i==len(starts)-1 else y+1680
   path=P/'tiles'/f'{n:03}_{i:02}.png';path.parent.mkdir(exist_ok=True)
   if not path.exists():im.crop((0,y,w,end)).save(path)
   jobs.append(dict(page=n,tile=i,path=str(path),y=y,width=w,height=end-y,keep_center_y=[top,bottom]))
 write(P/'review/tile_mapping.json',jobs);print('tiles',len(jobs),flush=True)
def inference(kind):
 os.environ.update(PADDLE_PDX_CACHE_HOME=CACHE,PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK='True',XDG_CACHE_HOME=CACHE,HF_HOME=CACHE+'/hf',OMP_NUM_THREADS='2')
 from paddleocr import PaddleOCR,LayoutDetection
 from importlib.metadata import version
 models=Path(CACHE)/'official_models'
 if kind=='raw':
  det='PP-OCRv5_mobile_det';rec='cyrillic_PP-OCRv5_mobile_rec'
  model=PaddleOCR(text_detection_model_name=det,text_recognition_model_name=rec,text_detection_model_dir=str(models/det),text_recognition_model_dir=str(models/rec),use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False,device='cpu',cpu_threads=2,enable_mkldnn=True,text_det_limit_side_len=1800,text_det_limit_type='max',text_recognition_batch_size=16,text_rec_score_thresh=0.0)
 else:model=LayoutDetection(model_name='PP-DocLayout-S',model_dir=str(models/'PP-DocLayout-S'),device='cpu',cpu_threads=1,enable_mkldnn=True)
 jobs=json.loads((P/'review/tile_mapping.json').read_text());profiles={x['pdf_page_number']:x for x in json.loads((P/'pages_profile.json').read_text())}
 for n in sorted(profiles):
  target=P/kind/f'{n:03}.json'
  if target.exists():continue
  lines=[];boxes=[];pagejobs=[j for j in jobs if j['page']==n]
  for j in pagejobs:
   dest=P/'tile_results'/kind/f'{n:03}_{j["tile"]:02}.json'
   if dest.exists():result=json.loads(dest.read_text())
   else:
    for attempt in range(2):
     try:
      result=list(model.predict(j['path']))[0].json
      if isinstance(result,str):result=json.loads(result)
      write(dest,result);break
     except Exception as e:
      print('FAIL',kind,n,j['tile'],attempt,type(e).__name__,str(e),flush=True)
      if attempt:raise
   r=result.get('res',result);off=j['y']
   if kind=='raw':
    for k,(t,poly,score) in enumerate(zip(r['rec_texts'],r['rec_polys'],r['rec_scores'])):
     poly=[[float(x),float(y)+off] for x,y in poly];xs,ys=zip(*poly);b=[min(xs),min(ys),max(xs),max(ys)];cy=(b[1]+b[3])/2
     if not j['keep_center_y'][0]<=cy<j['keep_center_y'][1]:continue
     lines.append(dict(id='',text=t,bbox=b,poly=poly,score=float(score),tile_source=dict(tile=j['tile'],raw_index=k,offset_y=off)))
   else:
    for b in r.get('boxes',[]):
     b=dict(b);c=list(b['coordinate']);c[1]+=off;c[3]+=off;b['coordinate']=c;b['tile_source']=j['tile'];boxes.append(b)
  if kind=='raw':
   lines.sort(key=lambda x:(round(x['bbox'][1]/7),x['bbox'][0]))
   for k,l in enumerate(lines):l['id']=str(k)
   result=dict(page=n,pdf_page_number=n,width=profiles[n]['image_width'],height=profiles[n]['image_height'],lines=lines,provenance=dict(engine='PP-OCRv5',detection=det,recognition=rec,language='kk-Cyrl',paddleocr_version=version('paddleocr'),paddlepaddle_version=version('paddlepaddle'),tiled=True,tile_height=1800,tile_overlap=240,overlap_rule='Each text center belongs to one core interval; original model objects retained per tile'))
  else:result=dict(res=dict(input_path=str(P/'original'/f'{n:03}.png'),page_index=n-1,boxes=boxes),provenance=dict(model='PP-DocLayout-S',tiled=True,boxes_are_unmerged_candidates=True))
  write(target,result);print('DONE',kind,n,len(lines) if kind=='raw' else len(boxes),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare_tiles()
 else:inference(sys.argv[1])
