"""Visible Unicode text reconstruction; retains only localized source graphics and text-free color patches.
Adapted from archived reference2012 sample/fit and math2023p2 vector painter.
"""
from pathlib import Path
import sys,json,io,time,ast,types,re,functools
sys.path.append('/workspace/workbook2019_paddle_env/lib/python3.12/site-packages')
import fitz,numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw
cv2.setNumThreads(1)
P=Path('/workspace/workbook2019_ocr_work');HIST=Path('/workspace/workbook2019_ocr_restore/history')
s=(HIST/'kazakh_reference2012_work/render_book.py').read_text();exec(s[s.index('fontpaths='):s.index('def build(')].replace('dark=(gray<175)&(chroma<80)','dark=(gray<165)&(dist>35)'),globals())
fontpaths['C']='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';fonts['C']=fitz.Font('china-s');pfonts['C']=ImageFont.truetype(io.BytesIO(fonts['C'].buffer),100)
# Import only the actual retained vector painter, without executing its book-specific module.
s=(HIST/'math2023p2_work/rebuild.py').read_text();tree=ast.parse(s);node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='paint_background');exec(ast.get_source_segment(s,node),globals())
MANUAL={
 11:[[.08,.60,.99,.96]],12:[[.52,.40,.94,.50]],13:[[.09,.35,.97,.68]],16:[[.1,.27,.88,.44]],17:[[.10,.18,.94,.49]],19:[[.08,.14,.94,.66]],21:[[.52,.15,.95,.60]],23:[[.12,.23,.94,.78]],24:[[.1,.58,.40,.78]],25:[[.10,.45,.52,.66]],27:[[.1,.20,.28,.74]],28:[[.10,.39,.97,.74]],29:[[.09,.14,.95,.91]],30:[[.08,.09,.95,.71]],31:[[.20,.25,.90,.37],[.16,.79,.88,.94]],32:[[.08,.59,.94,.90]],33:[[.13,.29,.94,.82]],38:[[.10,.12,.95,.40]],39:[[.10,.15,.88,.48]],46:[[.20,.22,.80,.46]],48:[[.20,.20,.92,.52]],52:[[.10,.20,.95,.38]],56:[[.60,.16,.94,.32]],57:[[.07,.30,.48,.48]],66:[[.09,.35,.95,.68]],67:[[.06,.57,.52,.79]],69:[[.13,.20,.84,.44]],72:[[.1,.32,.36,.56]],73:[[.10,.21,.90,.39]],74:[[.15,.50,.95,.77]],77:[[.09,.55,.45,.75]],78:[[.10,.21,.40,.42],[.10,.52,.44,.72]],79:[[.10,.25,.33,.45],[.30,.73,.70,.97]],80:[[.10,.51,.53,.72]],81:[[.38,.34,.96,.49]],82:[[.31,.22,.67,.37]]}
def regions(n,w,h,d):
 out=[[0,0,w,29],[0,h-27,w,h]] if n not in [36,37] else [[0,0,w,190],[0,h-65,w,h]]
 if n==1:return [[0,0,w,h]]
 out += [[int(a*w),int(b*h),int(c*w),int(e*h)] for a,b,c,e in MANUAL.get(n,[])]
 for a in d.get('math_regions',[]):out.append(list(map(int,a['bbox'])))
 # All graphical replacements need their full source bounds.
 for l in d['lines']:
  if l.get('source_graphic'):out.append(list(map(int,l['bbox'])))
 # Keep short labels in source form; native literal text is still included for searching.
 for l in d['lines']:
  b=l['bbox'];t=l['text'].strip()
  if t and (len(t)<=8 or '\t' in t or '\n' in t):out.append([max(0,int(b[0])-2),max(0,int(b[1])-2),min(w,int(b[2])+2),min(h,int(b[3])+2)])
 # One expansion from fixed boxes prevents partially duplicated words at image boundaries.
 fixed=out[:]
 for a in fixed:
  hits=[l['bbox'] for l in d['lines'] if l['text'].strip() and intersection(a,l['bbox'])>.15*area(l['bbox'])]
  if hits:out.append([max(0,int(min([a[0]]+[b[0] for b in hits]))-1),max(0,int(min([a[1]]+[b[1] for b in hits]))-1),min(w,int(max([a[2]]+[b[2] for b in hits]))+1),min(h,int(max([a[3]]+[b[3] for b in hits]))+1)])
 return out

def build(n,folder):
 global SX,SY,artwork_boxes
 start=time.time();d=json.loads((P/folder/f'{n:03}.json').read_text());rgb=np.array(Image.open(P/'original'/f'{n:03}.png').convert('RGB'));h,w=rgb.shape[:2];protected=regions(n,w,h,d);samples=[];removal=np.zeros((h,w),np.uint8)
 for l in order([x for x in d['lines'] if x['text'].strip()]):
  b=l['bbox'];graphic=any(intersection(b,a)>.55*area(b) for a in protected);sm=None if graphic else sample(rgb,b,False,protected)
  if not graphic and sm:
   x,y,x1,y1=sm['bbox'];removal[y:y1,x:x1]|=sm['full_mask']
  elif not graphic:protected.append(list(map(int,b)));graphic=True
  samples.append((l,sm,graphic))
 removal=cv2.dilate(removal,np.ones((3,3),np.uint8))
 for x,y,x1,y1 in protected:removal[y:y1,x:x1]=0
 bg=cv2.inpaint(rgb,removal,3,cv2.INPAINT_TELEA)
 # Scanned green/cyan heading paper must stay filled after glyph removal.
 # Use source row colors at removed pixels, preserving all non-text source texture.
 z0=rgb.astype('int16')
 for yy in range(30,min(h-27,335)):
  for cm in [((z0[yy,:,1]-z0[yy,:,0]>12)&(z0[yy,:,1]-z0[yy,:,2]>20)&(z0[yy,:,0]>90)),((z0[yy,:,1]-z0[yy,:,0]>10)&(z0[yy,:,2]-z0[yy,:,0]>10)&(z0[yy,:,0]>100))]:
   xs=np.where(cm)[0]
   if len(xs)>w*.30:
    use=(removal[yy]>0);use[:xs.min()]=False;use[xs.max()+1:]=False
    bg[yy,use]=np.median(rgb[yy,cm],axis=0).astype('uint8')
 # Remove all antialiased remnants around blue headings on white paper.
 for l,sm,graphic in samples:
  if graphic or sm is None:continue
  c=sm['color']
  if min(sm['background'])>230 and c[2]-c[0]>.12 and c[1]-c[0]>.08:
   x,y,x1,y1=map(int,l['bbox']);clear=np.ones((y1-y,x1-x),bool)
   for a in protected:
    if intersection([x,y,x1,y1],a)>0:clear[max(0,a[1]-y):min(y1-y,a[3]-y),max(0,a[0]-x):min(x1-x,a[2]-x)]=False
   bg[y:y1,x:x1][clear]=255
 # White paper flattening removes isolated scan speckles; graphics remain exact crops.
 z=bg.astype('int16');bg[((z.max(axis=2)-z.min(axis=2))<18)&(z.min(axis=2)>208)]=255
 bg[:2]=255;bg[-2:]=255;bg[:,:2]=255;bg[:,-2:]=255
 tiles=[]
 for y in range(30,h-27,150):
  for x in range(0,w,200):
   b=[x,y,min(w,x+200),min(h-27,y+150)]
   if any(intersection(b,a)>.2*area(b) for a in protected):continue
   patch=bg[b[1]:b[3],b[0]:b[2]].astype('int16');colored=(patch.max(axis=2)-patch.min(axis=2)>35)&(patch.min(axis=2)<225)
   if colored.mean()>.20:tiles.append(b)
 doc=fitz.open();page=doc.new_page(width=w,height=h)
 SX=SY=1;artwork_boxes=lambda _bg,_n:protected+tiles
 arts,paths=paint_background(page,bg,n)
 # Restore long colored grid lines from the original scan as true PDF paths.
 z=rgb.astype('int16');ink=((z.max(axis=2)-z.min(axis=2)>18)&(z.min(axis=2)<235)&(z[:,:,0]>110)&(z[:,:,2]>160)&(z[:,:,1]>100)&(z[:,:,2]-z[:,:,1]>-20)).astype('uint8')
 grid_vectors=0
 for axis,ker in [('h',np.ones((1,45),np.uint8)),('v',np.ones((45,1),np.uint8))]:
  closed=cv2.morphologyEx(ink,cv2.MORPH_CLOSE,np.ones((1,3) if axis=='h' else (3,1),np.uint8));opened=cv2.morphologyEx(closed,cv2.MORPH_OPEN,ker);cs,_=cv2.findContours(opened,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in cs:
   x,y,ww,hh=cv2.boundingRect(c)
   if not ((axis=='h' and hh<=7 and ww>=45) or (axis=='v' and ww<=7 and hh>=45)):continue
   box=[x,y,x+ww,y+hh]
   if any(intersection(box,a)>.25*area(box) for a in protected):continue
   pixels=rgb[y:y+hh,x:x+ww][ink[y:y+hh,x:x+ww]>0];col=tuple(float(v)/255 for v in np.median(pixels,axis=0))
   aa=(x,y+hh/2) if axis=='h' else (x+ww/2,y);bb=(x+ww,y+hh/2) if axis=='h' else (x+ww/2,y+hh)
   page.draw_line(aa,bb,color=col,width=max(.55,min(1.2,hh if axis=='h' else ww)));grid_vectors+=1
 spans=[]
 for l,sm,graphic in samples:
  text=l['text'].strip().replace('\n',' ').replace('\t',' ');b=l['bbox']
  if graphic:
   k='C' if any('\u3400'<=c<='\u9fff' for c in text) else 'U';fs=min(8,max(2,(b[3]-b[1])*.6));anchor=fitz.Point(b[0],b[1]+fs);sc=min(1,(b[2]-b[0])/max(.1,fonts[k].text_length(text,fontsize=fs)));page.insert_font(fontname=k,fontbuffer=fonts[k].buffer);page.insert_text(anchor,text,fontname=k,fontsize=fs,render_mode=3,morph=(anchor,fitz.Matrix(sc,1)))
  else:
   k='R'
   if n in [36,37]:k='SR'
   if n==86 and b[1]<110:k='I'
   if sm['color'][2]-sm['color'][0]>.12 and sm['color'][1]-sm['color'][0]>.10:k='B'
   if not all(fonts[k].has_glyph(ord(c)) for c in text):k='C' if any('\u3400'<=c<='\u9fff' for c in text) else 'U'
   pb=pfonts[k].getbbox(text,anchor='ls');hh,ww=sm['mask'].shape;fs=hh*100/max(1,pb[3]-pb[1]);fs=min(fs,40) if n!=2 else fs;sc=ww/max(.1,(pb[2]-pb[0])*fs/100);anchor=fitz.Point(sm['x']-pb[0]*fs/100*sc,sm['y']-pb[1]*fs/100);page.insert_font(fontname=k,fontbuffer=fonts[k].buffer);page.insert_text(anchor,text,fontname=k,fontsize=fs,color=sm['color'],morph=(anchor,fitz.Matrix(sc,1)))
  spans.append(dict(id=l['id'],text=text,bbox=b,font=k,fontsize=fs,graphic=graphic))
 target=P/'rebuilt_pages'/f'{n:03}.pdf';target.parent.mkdir(exist_ok=True);doc.subset_fonts();doc.save(target,deflate=True,garbage=1);doc.close();target.with_suffix('.json').write_text(json.dumps(dict(page=n,spans=spans,localized_graphic_regions=protected,text_free_color_tiles=tiles,vector_paths=paths,grid_vectors=grid_vectors),ensure_ascii=False,indent=2));print('REBUILT',n,'seconds',round(time.time()-start,2),flush=True)
if __name__=='__main__':
 for n in map(int,sys.argv[2:]):build(n,sys.argv[1])
