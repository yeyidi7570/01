"""Project text/vector reconstruction with source-preserved checkbox marks.
Adapted from retained digital_literacy_work and kazakh_rules2025 renderers.
A checkbox image is retained locally; adjacent choice text remains visible PDF text.
"""
from pathlib import Path
import sys,json,importlib.util,functools,io,re,time,inspect
sys.path.append('/workspace/ocr_work/venv/lib/python3.12/site-packages')
import fitz,numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw
cv2.setNumThreads(1)
P=Path('/workspace/kazakh_tests2016_work')
spec=importlib.util.spec_from_file_location('geometry','/workspace/math2023p2_work/rebuild.py');geo=importlib.util.module_from_spec(spec);spec.loader.exec_module(geo)
fontpaths={k:'/usr/share/fonts/truetype/liberation/LiberationSans-'+v+'.ttf' for k,v in {'R':'Regular','B':'Bold','I':'Italic','BI':'BoldItalic'}.items()};fontpaths['U']='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fonts={k:fitz.Font(fontfile=v) for k,v in fontpaths.items()};pfonts={k:ImageFont.truetype(v,100) for k,v in fontpaths.items()}
def intersection(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def area(a):return max(1,(a[2]-a[0])*(a[3]-a[1]))
def order(lines):return sorted(lines,key=lambda l:(round(l['bbox'][1]/7),l['bbox'][0]))
def checkbox_candidates(rgb):
 gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY);cs,hi=cv2.findContours(cv2.morphologyEx((gray<190).astype('uint8'),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),cv2.RETR_TREE,cv2.CHAIN_APPROX_SIMPLE);out=[]
 if hi is None:return out
 for i,c in enumerate(cs):
  x,y,w,h=cv2.boundingRect(c)
  if not (9<=w<=35 and 9<=h<=35 and .75<w/h<1.3 and hi[0][i][2]>=0 and cv2.contourArea(c)>.65*w*h):continue
  pp=cv2.approxPolyDP(c,1.1,True).reshape(-1,2)
  if len(pp)!=4:continue
  if not all(min(abs(xx-x),abs(xx-(x+w-1)))<=2.5 and min(abs(yy-y),abs(yy-(y+h-1)))<=2.5 for xx,yy in pp):continue
  box=[x,y,x+w,y+h]
  if not any(intersection(box,b)>.6*min(area(box),area(b)) for b in out):out.append(box)
 return out
def sample(rgb,b,excluded):
 h,w=rgb.shape[:2];x,y,x1,y1=[int(v) for v in b];x=max(0,x);y=max(0,y);x1=min(w,x1);y1=min(h,y1);patch=rgb[y:y1,x:x1]
 if not patch.size:return None
 gray=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY);mask=(gray<190).astype('uint8')*255
 # Long rules are graphics, not glyph strokes.
 hor=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((1,max(35,int(mask.shape[1]*.85))),np.uint8));ver=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((max(35,int(mask.shape[0]*.95)),1),np.uint8));mask[(hor>0)|(ver>0)]=0
 for a in excluded:
  if intersection(a,[x,y,x1,y1])>0:mask[max(0,int(a[1])-y):min(y1-y,int(a[3])-y),max(0,int(a[0])-x):min(x1-x,int(a[2])-x)]=0
 ys,xs=np.where(mask)
 if not len(xs):return None
 xa,ya,xb,yb=int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)
 color=np.percentile(patch[mask>0],20,axis=0)/255
 return dict(x=x+xa,y=y+ya,mask=mask[ya:yb,xa:xb],color=tuple(map(float,color)),full_mask=mask,bbox=[x,y,x1,y1])
@functools.lru_cache(maxsize=50000)
def template(text,k):
 f=pfonts[k];b=f.getbbox(text,anchor='ls');im=Image.new('L',(max(1,b[2]-b[0]+4),max(1,b[3]-b[1]+4)));ImageDraw.Draw(im).text((2-b[0],2-b[1]),text,font=f,fill=255);a=np.array(im);ys,xs=np.where(a>80)
 return (a[ys.min():ys.max()+1,xs.min():xs.max()+1] if len(xs) else a),b

def style(text,mask):
 if not all(fonts['R'].has_glyph(ord(c)) for c in text):return 'U'
 if text.isupper() and len(text)>3:return 'B'
 if 'Тест №' in text or 'Тест N' in text:return 'B'
 return 'R'

def hidden(page,text,b):
 rows=text.splitlines();size=min(16,max(2,(b[3]-b[1])/max(1,len(rows))*.65))
 for j,row in enumerate(rows):
  anchor=fitz.Point(b[0],b[1]+size*(j+1));scale=min(1,(b[2]-b[0])/max(.1,fonts['U'].text_length(row,fontsize=size)));page.insert_text(anchor,row,fontname='U',fontsize=size,render_mode=3,morph=(anchor,fitz.Matrix(scale,1)))

def build(n,folder):
 start=time.time();d=json.loads((P/folder/f'{n:03}.json').read_text());rgb=np.array(Image.open(P/'original'/f'{n:03}.png').convert('RGB'));h,w=rgb.shape[:2]
 g=P/'review/graphics.completed.json';protected=json.loads(g.read_text()).get(str(n),[]) if g.exists() else []
 protected=[list(map(int,a)) for a in protected]
 if n in [1,44]:protected=[[0,0,w,h]]
 candidates=checkbox_candidates(rgb);checkboxes=[[max(0,a[0]-2),max(0,a[1]-2),min(w,a[2]+2),min(h,a[3]+2)] for a in candidates];plans=[]
 for l in order([x for x in d['lines'] if x['text'].strip()]):
  full=l['text'].strip();b=l['bbox'];plain=full.replace('\n',' ');prefix=None;graphic=bool(l.get('id','').startswith('math_')) or any(intersection(b,a)>.65*area(b) for a in protected)
  if not graphic and plain.startswith(('□','☐')) and sum(plain.count(c) for c in ['□','☐'])==1:
   near=[a for a in candidates if abs((a[1]+a[3]-b[1]-b[3])/2)<12 and b[0]-40<=a[0]<=b[0]+35]
   if near:
    a=min(near,key=lambda a:abs((a[1]+a[3]-b[1]-b[3])/2)*3+abs(a[0]-b[0]));prefix=[max(0,a[0]-2),max(0,a[1]-2),min(w,a[2]+2),min(h,a[3]+2)];checkboxes.append(prefix);plain=plain[1:].strip()
   else:graphic=True;protected.append([max(0,int(b[0])-34),max(0,int(b[1])-3),min(w,int(b[2])+3),min(h,int(b[3])+3)])
  elif not graphic and any(c in plain for c in ['□','☐','☑','√']):
   graphic=True;protected.append([max(0,int(b[0])-3),max(0,int(b[1])-3),min(w,int(b[2])+3),min(h,int(b[3])+3)])
  # Very short answer labels cannot be fitted reliably from a checkbox-wide
  # OCR rectangle. Retain the small original row, never the whole page.
  if not graphic and prefix and len(plain)<=8:
   graphic=True;protected.append([min(prefix[0],int(b[0])),min(prefix[1],int(b[1])),max(prefix[2],int(b[2])+2),max(prefix[3],int(b[3])+2)])
  if '___' in full:
   graphic=True;protected.append([max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)])
  if n==41 and b[1]<204:
   graphic=True;protected.append([max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)])
  plans.append((l,full,plain,prefix,graphic))
 protected+=checkboxes
 protected=[[max(0,int(a[0])),max(0,int(a[1])),min(w,int(a[2])),min(h,int(a[3]))] for a in protected if area(a)>0]
 removal=np.zeros((h,w),np.uint8);samples=[]
 for l,full,text,prefix,graphic in plans:
  bb=list(l['bbox']);margin=max(0,int((bb[3]-bb[1]-25)/2)) if n not in [41,42] and not text.isupper() and 'Тест №' not in text else 0
  sample_box=[max(bb[0],prefix[2]+1) if prefix else bb[0],bb[1]+margin,bb[2],bb[3]-margin]
  sm=sample(rgb,sample_box,checkboxes) if not graphic and text else None
  if sm:
   x,y,x1,y1=map(int,l['bbox']);removal[y:y1,x:x1]|=(cv2.cvtColor(rgb[y:y1,x:x1],cv2.COLOR_RGB2GRAY)<210).astype('uint8')*255
  elif not graphic and text:
   b=l['bbox'];graphic=True;protected.append([max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)])
  samples.append((l,full,text,prefix,graphic,sm))
 removal=cv2.dilate(removal,np.ones((3,3),np.uint8))
 for x,y,x1,y1 in protected:removal[y:y1,x:x1]=0
 bg=cv2.inpaint(rgb,removal,3,cv2.INPAINT_TELEA);paper=bg.min(axis=2)>249
 for x,y,x1,y1 in protected:paper[y:y1,x:x1]=False
 bg[paper]=255;bg[:4]=255;bg[-4:]=255;bg[:,:25]=255;bg[:,-25:]=255
 doc=fitz.open();page=doc.new_page(width=w,height=h)
 for k,f in fonts.items():page.insert_font(fontname=k,fontbuffer=f.buffer)
 geo.P=P;geo.W=w;geo.H=h;geo.SX=geo.SY=1;geo.artwork_boxes=lambda _bg,_n:protected
 arts,paths=geo.paint_background(page,bg,n) if n not in [2,43] else (0,0);spans=[]
 for l,full,text,prefix,graphic,sm in samples:
  if graphic:hidden(page,full,l['bbox']);k='U';fs=0
  else:
   if prefix:hidden(page,'□',prefix)
   if text and sm:
    k=style(text,sm['mask']);pb=pfonts[k].getbbox(text,anchor='ls');hh,ww=sm['mask'].shape;fs=hh*100/max(1,pb[3]-pb[1]);fs=(14.2 if n in [41,42] else (min(fs,25) if not text.isupper() else fs));sc=ww/max(.1,(pb[2]-pb[0])*fs/100);anchor=fitz.Point(sm['x']-pb[0]*fs/100*sc,sm['y']-pb[1]*fs/100);
    anchor=fitz.Point(sm['x']-pb[0]*fs/100*sc,(l['bbox'][1]+l['bbox'][3])/2+fs*.30)
    page.insert_text(anchor,text,fontname=k,fontsize=fs,color=sm['color'],morph=(anchor,fitz.Matrix(sc,1)))
   else:k='U';fs=0
  spans.append(dict(id=l['id'],text=full,rendered_text=text,bbox=l['bbox'],graphic=graphic,font=k,fontsize=fs,checkbox_source_bbox=prefix))
 target=P/'rebuilt_pages'/f'{n:03}.pdf';target.parent.mkdir(exist_ok=True);doc.subset_fonts();doc.save(target,deflate=True,garbage=1);doc.close();target.with_suffix('.json').write_text(json.dumps(dict(page=n,spans=spans,localized_graphic_regions=protected,artworks=arts,paths=paths,native_choice_text=True),ensure_ascii=False,indent=2));print('REBUILT',n,'spans',len(spans),'checkboxes',len(checkboxes),'graphics',arts,'seconds',round(time.time()-start,1),flush=True)
if __name__=='__main__':
 for n in map(int,sys.argv[2:]):build(n,sys.argv[1])
