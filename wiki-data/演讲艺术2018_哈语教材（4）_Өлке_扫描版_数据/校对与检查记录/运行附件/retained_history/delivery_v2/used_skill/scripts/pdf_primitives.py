"""Extracted executed PDF primitives; see validation/delivery_provenance.json.
No historical module is imported or executed at run time.
"""
from pathlib import Path
import io,functools
import fitz,numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw
SX=SY=1
artwork_boxes=lambda bg,n:[]
fontpaths={};fonts={};pfonts={}
def configure_fonts(overrides=None):
 global fontpaths,fonts,pfonts
 fontpaths={k:'/usr/share/fonts/truetype/liberation/LiberationSerif-'+v+'.ttf' for k,v in {'R':'Regular','B':'Bold','I':'Italic','BI':'BoldItalic'}.items()}
 fontpaths.update({k:'/usr/share/fonts/truetype/liberation/LiberationSans-'+v+'.ttf' for k,v in {'SR':'Regular','SB':'Bold','SI':'Italic','SBI':'BoldItalic'}.items()})
 fontpaths['U']='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
 fontpaths.update(overrides or {})
 for k,v in fontpaths.items():
  if not Path(v).is_file():raise FileNotFoundError(f'Font {k} missing: {v}; install Liberation/DejaVu or set font_paths in config')
 fonts={k:fitz.Font(fontfile=v) for k,v in fontpaths.items()};pfonts={k:ImageFont.truetype(v,100) for k,v in fontpaths.items()}
 fonts['C']=fitz.Font('china-s');pfonts['C']=ImageFont.truetype(io.BytesIO(fonts['C'].buffer),100)


def intersection(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))

def area(a):return max(1,(a[2]-a[0])*(a[3]-a[1]))

def order(lines):
 rows=[]
 for l in sorted(lines,key=lambda x:((x['bbox'][1]+x['bbox'][3])/2,x['bbox'][0])):
  b=l['bbox'];cy=(b[1]+b[3])/2;h=b[3]-b[1]
  match=next((r for r in reversed(rows[-5:]) if abs(r['cy']-cy)<min(r['h'],h)*.45),None)
  if match:match['ls'].append(l)
  else:rows.append(dict(cy=cy,h=h,ls=[l]))
 return [l for r in rows for l in sorted(r['ls'],key=lambda x:x['bbox'][0])]

def template(text,k):
 f=pfonts[k];b=f.getbbox(text,anchor='ls');im=Image.new('L',(max(1,b[2]-b[0]+4),max(1,b[3]-b[1]+4)));ImageDraw.Draw(im).text((2-b[0],2-b[1]),text,font=f,fill=255);a=np.array(im);ys,xs=np.where(a>80)
 return (a[ys.min():ys.max()+1,xs.min():xs.max()+1] if len(xs) else a),b

def sample(rgb,b,drop_dots=False,excluded=()):
 h,w=rgb.shape[:2];x,y,x1,y1=[int(v) for v in b];x=max(0,x);y=max(0,y);x1=min(w,x1);y1=min(h,y1);patch=rgb[y:y1,x:x1]
 if not patch.size:return None
 border=np.concatenate([patch[:2].reshape(-1,3),patch[-2:].reshape(-1,3),patch[:,:2].reshape(-1,3),patch[:,-2:].reshape(-1,3)])
 q=border//16;codes=q[:,0].astype(int)*256+q[:,1].astype(int)*16+q[:,2];code=np.bincount(codes,minlength=4096).argmax();bg=np.median(border[codes==code],axis=0)
 dist=np.linalg.norm(patch.astype(float)-bg,axis=2);gray=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY);chroma=patch.max(axis=2).astype('int16')-patch.min(axis=2).astype('int16');dark=(gray<165)&(dist>35);mask=(dark if dark.sum()>max(5,patch.shape[0]*patch.shape[1]*.008) else (dist>60)).astype('uint8')*255
 ys,xs=np.where(mask)
 if not len(xs):return None
 # Preserve long grid lines instead of treating them as font strokes.
 hor=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((1,max(40,int(mask.shape[1]*.85))),np.uint8));ver=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((max(40,int(mask.shape[0]*.95)),1),np.uint8));mask[(hor>0)|(ver>0)]=0
 for a in excluded:
  if intersection(a,[x,y,x1,y1])>0:mask[max(0,int(a[1])-y):min(y1-y,int(a[3])-y),max(0,int(a[0])-x):min(x1-x,int(a[2])-x)]=0
 full_mask=mask.copy()
 # Bounding rectangles can include descenders from the preceding line. Fit
 # only the dominant physical ink row; clear the whole original OCR ink mask.
 # Speech2018 scan has horizontal sampling gaps inside glyphs; retain the full glyph mask.
 if drop_dots:
  nc,lab,stats,_=cv2.connectedComponentsWithStats((mask>0).astype('uint8'))
  for i in range(1,nc):
   if stats[i,cv2.CC_STAT_HEIGHT]<=4 and stats[i,cv2.CC_STAT_WIDTH]<=4:mask[lab==i]=0;full_mask[lab==i]=0
 ys,xs=np.where(mask)
 if not len(xs):return None
 xa,ya,xb,yb=int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1);fg=patch[mask>0];d=dist[mask>0];color=np.median(fg[d>=np.percentile(d,65)],axis=0)/255
 return dict(x=x+xa,y=y+ya,mask=mask[ya:yb,xa:xb],color=tuple(map(float,color)),full_mask=full_mask,bbox=[x,y,x1,y1],background=bg)

def paint_background(page,bg,n):
 art=artwork_boxes(bg,n);vec=bg.copy()
 for x,y,x1,y1 in art:vec[y:y1,x:x1]=255
 # Flat panels, grids, boxes and diagrams are real filled PDF vector paths.
 pal=Image.fromarray(vec).quantize(colors=48,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE);idx=np.array(pal);colors=np.array(pal.getpalette(),dtype='uint8').reshape(-1,3)
 paths=0
 for k,col in enumerate(colors[:48]):
  if np.min(col)>250:continue
  m=(idx==k).astype('uint8');cs,hierarchy=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE);shape=page.new_shape();have=False;thin=page.new_shape();hthin=False
  for c in cs:
   if len(c)<2:continue
   area=cv2.contourArea(c)
   bx,by,bw,bh=cv2.boundingRect(c)
   if area<4 and max(bw,bh)<10 and np.min(col)>160:continue
   c=cv2.approxPolyDP(c,.35,True).reshape(-1,2)
   if len(c)<2:continue
   pts=[fitz.Point(float(x)*SX,float(y)*SY) for x,y in c]
   if area<.8:
    if len(pts)>=2:thin.draw_polyline(pts);hthin=True
   else:shape.draw_polyline(pts+[pts[0]]);have=True
   paths+=1
  color=tuple(float(v)/255 for v in col)
  if have:shape.finish(color=color,fill=color,width=.50,even_odd=True,closePath=True);shape.commit()
  if hthin:thin.finish(color=color,width=.38,closePath=False);thin.commit()
 for x,y,x1,y1 in art:
  buf=io.BytesIO();Image.fromarray(bg[y:y1,x:x1]).save(buf,format='PNG');page.insert_image(fitz.Rect(x*SX,y*SY,x1*SX,y1*SY),stream=buf.getvalue())
 # Recover continuous and dotted grid rules after the text has been removed.
 g=cv2.cvtColor(bg,cv2.COLOR_RGB2GRAY);dark=(g<170).astype('uint8')*255
 for typ in ['h','v']:
  closed=cv2.morphologyEx(dark,cv2.MORPH_CLOSE,np.ones((1,5) if typ=='h' else (5,1),np.uint8))
  opened=cv2.morphologyEx(closed,cv2.MORPH_OPEN,np.ones((1,60) if typ=='h' else (60,1),np.uint8))
  cs,_=cv2.findContours(opened,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in cs:
   x,y,w,h=cv2.boundingRect(c)
   if not ((typ=='h' and h<=7 and w>=60) or (typ=='v' and w<=7 and h>=60)):continue
   if any(max(0,min(x+w,a[2])-max(x,a[0]))*max(0,min(y+h,a[3])-max(y,a[1]))>.3*w*h for a in art):continue
   yy=y+h//2;xx=x+w//2
   coverage=float((dark[yy,x:x+w]>0).mean()) if typ=='h' else float((dark[y:y+h,xx]>0).mean())
   pixels=bg[y:y+h,x:x+w][dark[y:y+h,x:x+w]>0];color=tuple(float(v)/255 for v in np.median(pixels,axis=0)) if len(pixels) else (.5,.5,.5)
   a=(x*SX,yy*SY) if typ=='h' else (xx*SX,y*SY);b=((x+w)*SX,yy*SY) if typ=='h' else (xx*SX,(y+h)*SY)
   page.draw_line(a,b,color=color,width=.35,dashes='[.6 1] 0' if coverage<.8 else None)
 return len(art),paths
