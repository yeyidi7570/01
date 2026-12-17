"""Source-vs-render check of blank-area horizontal rules; no OCR/text mutations."""
from pathlib import Path
import sys,json
sys.path.append('/workspace/workbook2019_paddle_env/lib/python3.12/site-packages')
import fitz,cv2,numpy as np
from PIL import Image
cv2.setNumThreads(1);p=Path('/workspace/workbook2019ru4_ocr_work');flags=[];checked=0
for n in range(2,86):
 f=p/'rebuilt_pages'/f'{n:03}.pdf'
 if not f.exists():continue
 a=np.array(Image.open(p/'original'/f'{n:03}.png').convert('RGB'));doc=fitz.open(f);px=doc[0].get_pixmap();b=np.frombuffer(px.samples,np.uint8).reshape(px.height,px.width,px.n)[:,:,:3];doc.close();h,w=a.shape[:2]
 if b.shape!=a.shape:b=cv2.resize(b,(w,h))
 d=json.loads((p/'final_v2'/f'{n:03}.json').read_text());z=a.astype('int16');src=((z.max(2)-z.min(2)<85)&(z.max(2)<220)).astype('uint8');dst=((b.max(2)-b.min(2)<100)&(b.min(2)<220)).astype('uint8');dst=cv2.dilate(dst,np.ones((7,7),np.uint8));src[:40]=0;src[-65:]=0
 for l in d['lines']:
  if l['text'].strip():
   x,y,x1,y1=map(int,l['bbox']);src[max(0,y-3):min(h,y1+3),max(0,x-3):min(w,x1+3)]=0
 lines=cv2.HoughLinesP(src,1,np.pi/180,70,minLineLength=130,maxLineGap=5)
 if lines is None:continue
 for x,y,x1,y1 in lines[:,0]:
  if abs(y1-y)>12 or abs(x1-x)<130:continue
  xx=np.linspace(x,x1,100).astype(int);yy=np.linspace(y,y1,100).astype(int);score=float(dst[yy,xx].mean());checked+=1
  if score<.72:flags.append({'page':n,'line':[int(x),int(y),int(x1),int(y1)],'coverage':round(score,3)})
r={'source_horizontal_rules_checked':checked,'low_coverage_candidates':flags,'note':'Heuristic source-render rule continuity test; flagged segments require original visual inspection, never automatic content additions.'};(p/'review/answer_line_validation.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps(r,ensure_ascii=False,indent=2))
