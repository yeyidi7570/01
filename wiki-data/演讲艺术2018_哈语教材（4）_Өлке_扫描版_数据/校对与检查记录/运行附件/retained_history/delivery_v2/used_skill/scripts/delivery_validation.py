"""Read-only comparison of rebuilt lines and source lines; no OCR rerun or mutations.
Flags are visual-review candidates, not automatic corrections.
"""
import argparse,sys,json
from pathlib import Path
from delivery_common import *

def main(a):
 if a.opencv_site_packages:sys.path.append(a.opencv_site_packages)
 import fitz,numpy as np,cv2
 from PIL import Image
 cv2.setNumThreads(1);w=Path(a.work);run=Path(a.run_dir);p=read(run/'render_plan.json');final=Path(p['final_dir']);flags=[];checked=0
 for n in scoped(w,a.pages):
  image=np.array(Image.open(w/'original'/f'{n:03}.png').convert('RGB'));doc=fitz.open(run/'rebuilt_pages'/f'{n:03}.pdf');px=doc[0].get_pixmap();dest=np.frombuffer(px.samples,np.uint8).reshape(px.height,px.width,px.n)[:,:,:3];doc.close();h,ww=image.shape[:2]
  if image.shape!=dest.shape:dest=cv2.resize(dest,(ww,h))
  z=image.astype('int16');src=((z.max(2)-z.min(2)<85)&(z.max(2)<220)).astype('uint8');dst=((dest.max(2)-dest.min(2)<100)&(dest.min(2)<220)).astype('uint8');dst=cv2.dilate(dst,np.ones((7,7),np.uint8));src[:40]=0;src[-65:]=0
  for l in read(final/f'{n:03}.json')['lines']:
   if l['text'].strip():
    x,y,x1,y1=map(int,l['bbox']);src[max(0,y-3):min(h,y1+3),max(0,x-3):min(ww,x1+3)]=0
  lines=cv2.HoughLinesP(src,1,np.pi/180,70,minLineLength=130,maxLineGap=5)
  if lines is None:continue
  for x,y,x1,y1 in lines[:,0]:
   if abs(y1-y)>12 or abs(x1-x)<130:continue
   xx=np.linspace(x,x1,100).astype(int);yy=np.linspace(y,y1,100).astype(int);score=float(dst[yy,xx].mean());checked+=1
   if score<.72:flags.append({'page':n,'line':[int(x),int(y),int(x1),int(y1)],'coverage':round(score,3)})
 put(a.output,{'source_horizontal_rules_checked':checked,'low_coverage_candidates':flags,'note':'Heuristic from executed workbook check; not text completeness proof. Inspect flags against source; never add rules that were not present.'});print('Rules checked:',checked,'visual candidates:',len(flags))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',required=True);p.add_argument('--run-dir',required=True);p.add_argument('--pages',default='all');p.add_argument('--opencv-site-packages');p.add_argument('--output',required=True);main(p.parse_args())
