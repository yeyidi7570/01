"""Rebuild long pages as visible text and vector backgrounds, with localized source graphics."""
from pathlib import Path
import sys, json, importlib.util, functools, io, re, time, inspect
sys.path.append('/workspace/ocr_work/venv/lib/python3.12/site-packages')
import fitz,numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw
cv2.setNumThreads(1)
P=Path('/workspace/kazakh_reference2012_work')
spec=importlib.util.spec_from_file_location('geometry','/workspace/math2023p2_work/rebuild.py');geo=importlib.util.module_from_spec(spec);spec.loader.exec_module(geo)
# Adjacent quantized-color polygons need a small overlap to avoid white seams.
exec(inspect.getsource(geo.paint_background).replace('width=.50','width=1.8').replace('width=.38','width=.8'),geo.__dict__)
fontpaths={k:'/usr/share/fonts/truetype/liberation/LiberationSerif-'+v+'.ttf' for k,v in {'R':'Regular','B':'Bold','I':'Italic','BI':'BoldItalic'}.items()}
fontpaths.update({k:'/usr/share/fonts/truetype/liberation/LiberationSans-'+v+'.ttf' for k,v in {'SR':'Regular','SB':'Bold','SI':'Italic','SBI':'BoldItalic'}.items()})
fontpaths['U']='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fonts={k:fitz.Font(fontfile=v) for k,v in fontpaths.items()};pfonts={k:ImageFont.truetype(v,100) for k,v in fontpaths.items()}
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
@functools.lru_cache(maxsize=50000)
def template(text,k):
 f=pfonts[k];b=f.getbbox(text,anchor='ls');im=Image.new('L',(max(1,b[2]-b[0]+4),max(1,b[3]-b[1]+4)));ImageDraw.Draw(im).text((2-b[0],2-b[1]),text,font=f,fill=255);a=np.array(im);ys,xs=np.where(a>80)
 return (a[ys.min():ys.max()+1,xs.min():xs.max()+1] if len(xs) else a),b
def sample(rgb,b,drop_dots=False,excluded=()):
 h,w=rgb.shape[:2];x,y,x1,y1=[int(v) for v in b];x=max(0,x);y=max(0,y);x1=min(w,x1);y1=min(h,y1);patch=rgb[y:y1,x:x1]
 if not patch.size:return None
 border=np.concatenate([patch[:2].reshape(-1,3),patch[-2:].reshape(-1,3),patch[:,:2].reshape(-1,3),patch[:,-2:].reshape(-1,3)])
 q=border//16;codes=q[:,0].astype(int)*256+q[:,1].astype(int)*16+q[:,2];code=np.bincount(codes,minlength=4096).argmax();bg=np.median(border[codes==code],axis=0)
 dist=np.linalg.norm(patch.astype(float)-bg,axis=2);gray=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY);chroma=patch.max(axis=2).astype('int16')-patch.min(axis=2).astype('int16');dark=(gray<175)&(chroma<80);mask=(dark if dark.sum()>max(5,patch.shape[0]*patch.shape[1]*.008) else (dist>60)).astype('uint8')*255
 ys,xs=np.where(mask)
 if not len(xs):return None
 # Preserve long grid lines instead of treating them as font strokes.
 hor=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((1,max(40,int(mask.shape[1]*.85))),np.uint8));ver=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((max(40,int(mask.shape[0]*.95)),1),np.uint8));mask[(hor>0)|(ver>0)]=0
 for a in excluded:
  if intersection(a,[x,y,x1,y1])>0:mask[max(0,int(a[1])-y):min(y1-y,int(a[3])-y),max(0,int(a[0])-x):min(x1-x,int(a[2])-x)]=0
 full_mask=mask.copy()
 # Bounding rectangles can include descenders from the preceding line. Fit
 # only the dominant physical ink row; clear the whole original OCR ink mask.
 counts=(mask>0).sum(axis=1);active=(counts>max(1,mask.shape[1]*.008)).astype('uint8');active=cv2.morphologyEx(active.reshape(-1,1),cv2.MORPH_CLOSE,np.ones((2,1),np.uint8)).ravel();bands=[];st=None
 for yy,v in enumerate(list(active)+[0]):
  if v and st is None:st=yy
  elif not v and st is not None:bands.append((counts[st:yy].sum(),st,yy));st=None
 if bands:
  _,lo,hi=max(bands);mask[:max(0,lo-1)]=0;mask[min(len(mask),hi+1):]=0
 if drop_dots:
  nc,lab,stats,_=cv2.connectedComponentsWithStats((mask>0).astype('uint8'))
  for i in range(1,nc):
   if stats[i,cv2.CC_STAT_HEIGHT]<=4 and stats[i,cv2.CC_STAT_WIDTH]<=4:mask[lab==i]=0;full_mask[lab==i]=0
 ys,xs=np.where(mask)
 if not len(xs):return None
 xa,ya,xb,yb=int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1);fg=patch[mask>0];d=dist[mask>0];color=np.median(fg[d>=np.percentile(d,65)],axis=0)/255
 return dict(x=x+xa,y=y+ya,mask=mask[ya:yb,xa:xb],color=tuple(map(float,color)),full_mask=full_mask,bbox=[x,y,x1,y1],background=bg)
def style(text,sm):
 mask=sm['mask'];h,w=mask.shape;obs=mask>80;scores=[]
 bg=sm['background'];col=sm['color']
 if text.isupper() and sum(c.isalpha() for c in text)>4:return 'SB'
 if bg[1]-bg[0]>12 or col[2]-col[0]>.12:return 'SB'
 for k in ['R','B','I','BI']:
  if not all(fonts[k].has_glyph(ord(c)) for c in text):continue
  a,_=template(text,k);tm=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA)>80
  score=np.logical_and(obs,tm).sum()/max(1,np.logical_or(obs,tm).sum())-.6*abs(obs.mean()-tm.mean());scores.append((score,k))
 if not scores:return 'U'
 best=max(scores);base=next((z[0] for z in scores if z[1]=='R'),-1)
 return best[1] if best[0]>base+.07 else 'R'
def build(n,folder):
 start=time.time();style_regions=json.loads((P/'review/styles.completed.json').read_text()).get(str(n),[]) if (P/'review/styles.completed.json').exists() else [];d=json.loads((P/folder/f'{n:03}.json').read_text());rgb=np.array(Image.open(P/'original'/f'{n:03}.png').convert('RGB'));h,w=rgb.shape[:2]
 regionpath=P/'review/graphics.completed.json'
 if regionpath.exists():protected=json.loads(regionpath.read_text()).get(str(n),[])
 else:
  r=P/'round1'/f'{n:03}.json';protected=[z['bbox'] for z in json.loads(r.read_text()).get('graphic_regions',[])] if r.exists() else []
 protected+= [z['bbox'] for z in d.get('math_regions',[])]
 if n in [3,*range(5,74)]:protected += [[0,0,w,122],[0,122,144,1490],[1058,122,w,1490],[0,1490,w,h]]
 if n in [1,76]:protected=[[0,0,w,h]]
 protected=[[max(0,int(a[0])),max(0,int(a[1])),min(w,int(a[2])),min(h,int(a[3]))] for a in protected if a[2]>a[0] and a[3]>a[1]]
 # Collect all short-label source patches before sampling any adjacent line.
 for q in d['lines']:
  t=q['text'].strip();b=q['bbox']
  if t and (len(t)<=8 or '\t' in t or '\n' in t) and not any(intersection(b,a)>.65*area(b) for a in protected):protected.append([max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)])
 removal=np.zeros((h,w),np.uint8);samples=[]
 for l in order([x for x in d['lines'] if x['text'].strip()]):
  b=l['bbox'];t=l['text'].strip();graphic=str(l.get('id','')).startswith('math_') or any(intersection(b,a)>.65*area(b) for a in protected)
  if not graphic and (len(t)<=8 or '\t' in t or '\n' in t):
   protected.append([max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)]);graphic=True
  sm=None if graphic else sample(rgb,b,n in [69,70],protected)
  if not graphic and sm:
   x,y,x1,y1=sm['bbox'];removal[y:y1,x:x1]|=sm['full_mask']
  elif not graphic:
   a=[max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)];protected.append(a);graphic=True
  samples.append((l,sm,graphic))
 removal=cv2.dilate(removal,np.ones((3,3),np.uint8))
 for x,y,x1,y1 in protected:removal[y:y1,x:x1]=0
 bg=rgb.copy()
 for y in range(0,h,1600):
  lo=max(0,y-24);hi=min(h,y+1624);patched=cv2.inpaint(rgb[lo:hi],removal[lo:hi],3,cv2.INPAINT_TELEA);end=min(h,y+1600);bg[y:end]=patched[y-lo:end-lo]
 if n==69:
  ar=bg[1555:1628,240:690];z=ar.astype('int16');bad=((z.max(axis=2)-z.min(axis=2)<35)&(z.mean(axis=2)<170)).astype('uint8')*255
  bg[1555:1628,240:690]=cv2.inpaint(ar,bad,4,cv2.INPAINT_TELEA)
 doc=fitz.open();page=doc.new_page(width=w,height=h)
 for k,f in fonts.items():page.insert_font(fontname=k,fontbuffer=f.buffer)
 paper=(bg.min(axis=2)>249)
 for xa,ya,xb,yb in protected:paper[ya:yb,xa:xb]=False
 bg[paper]=255
 bg[:4]=255;bg[-4:]=255;bg[:,:4]=255;bg[:,-4:]=255
 geo.P=P;geo.W=w;geo.H=h;geo.SX=geo.SY=1;geo.artwork_boxes=lambda _bg,_n:protected
 # Preserve inpainted colored paper/texture as small background patches.
 # These patches contain no reconstructed native glyphs and are NOT source-page
 # overlays. Source graphics and short labels were protected separately above.
 background_tiles=[]
 if n in [3,*range(5,74)]:
  for yy in range(122,1490,180):
   for xx in range(144,1058,220):
    box=[xx,yy,min(1058,xx+220),min(1490,yy+180)];patch=bg[box[1]:box[3],box[0]:box[2]].astype('int16');cyan=(patch[:,:,1]-patch[:,:,0]>12)&(patch[:,:,2]-patch[:,:,0]>12)
    if cyan.mean()>.02:background_tiles.append(box)
 geo.artwork_boxes=lambda _bg,_n:protected+background_tiles
 arts,paths=geo.paint_background(page,bg,n) if n not in [2,75] else (0,0);spans=[]

 # Recover the original cyan grid as explicit PDF vectors on top of the
 # text-free paper patches. Thin lines stay tied to original coordinates.
 z=rgb.astype('int16');cyan=((z[:,:,0]<200)&(z[:,:,1]-z[:,:,0]>20)&(z[:,:,2]-z[:,:,0]>20)).astype('uint8')
 grid_vectors=0
 for axis,ker in [('h',np.ones((1,50),np.uint8)),('v',np.ones((50,1),np.uint8))]:
  closed=cv2.morphologyEx(cyan,cv2.MORPH_CLOSE,np.ones((1,3) if axis=='h' else (3,1),np.uint8));opened=cv2.morphologyEx(closed,cv2.MORPH_OPEN,ker);cs,_=cv2.findContours(opened,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in cs:
   x,y,ww,hh=cv2.boundingRect(c)
   if x<145 or x+ww>1058 or y<122 or y+hh>1490:continue
   if not ((axis=='h' and hh<=7 and ww>=50) or (axis=='v' and ww<=7 and hh>=50)):continue
   box=[x,y,x+ww,y+hh]
   if any(intersection(box,a)>.25*area(box) for a in protected):continue
   ink=rgb[y:y+hh,x:x+ww][cyan[y:y+hh,x:x+ww]>0];col=tuple(float(v)/255 for v in np.median(ink,axis=0))
   aa=(x,y+hh/2) if axis=='h' else (x+ww/2,y);bb=(x+ww,y+hh/2) if axis=='h' else (x+ww/2,y+hh)
   page.draw_line(aa,bb,color=col,width=1);grid_vectors+=1
 for l,sm,graphic in samples:
  text=l['text'].strip().replace('\n',' ').replace('\t',' ');b=l['bbox']
  if graphic:
   k='U';fs=4;anchor=fitz.Point(b[0],b[1]+fs);sc=min(1,(b[2]-b[0])/max(.1,fonts[k].text_length(text,fontsize=fs)));page.insert_text(anchor,text,fontname=k,fontsize=fs,render_mode=3,morph=(anchor,fitz.Matrix(sc,1)))
  else:
   k=style(text,sm)
   candidates=[r for r in style_regions if intersection(b,r['bbox'])>.50*area(b)]
   if candidates:k=min(candidates,key=lambda r:area(r['bbox']))['font']
   if n in [69,70]:k='SB' if text=='МАЗМҰНЫ' else ('B' if n==70 or text.isupper() else 'R')
   if not all(fonts[k].has_glyph(ord(c)) for c in text):k='U'
   pb=pfonts[k].getbbox(text,anchor='ls');hh,ww=sm['mask'].shape;fs=hh*100/max(1,pb[3]-pb[1]);fs=min(fs,32) if n not in [1,3,76] and not text.isupper() else fs;sc=ww/max(.1,(pb[2]-pb[0])*fs/100);anchor=fitz.Point(sm['x']-pb[0]*fs/100*sc,sm['y']-pb[1]*fs/100);page.insert_text(anchor,text,fontname=k,fontsize=fs,color=sm['color'],morph=(anchor,fitz.Matrix(sc,1)))
  spans.append(dict(id=l['id'],text=text,bbox=b,graphic=graphic,font=k,fontsize=fs))
 target=P/'rebuilt_pages'/f'{n:03}.pdf';target.parent.mkdir(exist_ok=True);doc.subset_fonts();doc.save(target,deflate=True,garbage=1);doc.close()
 (target.with_suffix('.json')).write_text(json.dumps(dict(page=n,spans=spans,localized_graphic_regions=protected,inpainted_background_tiles=background_tiles,artworks=arts,paths=paths,grid_vectors=grid_vectors),ensure_ascii=False,indent=2))
 print('REBUILT',n,'spans',len(spans),'graphics',arts,'seconds',round(time.time()-start,1),flush=True)
if __name__=='__main__':
 folder=sys.argv[1]
 for n in map(int,sys.argv[2:]):build(n,folder)
