from pathlib import Path
import json
p=Path('/workspace/workbook2019p3_ocr_work');prev=Path('/workspace/workbook2019p2_ocr_work');g={}
def walk(obj,page=None):
 if isinstance(obj,list):
  for x in obj:walk(x,page)
 elif isinstance(obj,dict):
  page=obj.get('page',page)
  if page and 'bbox' in obj:g.setdefault(str(page),[]).append(obj['bbox'])
  for k,v in obj.items():
   if isinstance(v,(list,dict)) and k!='bbox':walk(v,page)
for f in sorted((p/'review').glob('graphics_a*.json')):walk(json.loads(f.read_text()))
# Source-observed blank-step forms: maintain inline text/answer-line relationships.
forms={20:[[90,330,880,470]],21:[[75,550,880,910]],25:[[75,145,745,290]],27:[[80,145,890,255]],38:[[95,275,870,355]],43:[[70,845,675,1090]],72:[[65,300,470,735]],85:[[85,115,900,225]],92:[[70,185,485,500]]}
for n,rs in forms.items():g.setdefault(str(n),[]).extend(rs)
(p/'review/source_graphics_selected.json').write_text(json.dumps(g,ensure_ascii=False,indent=2)+'\n')
(p/'review/source_forms_selected.json').write_text(json.dumps(forms,ensure_ascii=False,indent=2)+'\n')
(p/'review/empty_selector_circles.json').write_text('{}\n')
s=(prev/'render_book.py').read_text().replace('/workspace/workbook2019p2_ocr_work','/workspace/workbook2019p3_ocr_work').replace('if n==85 and b[1]<110','if n==93 and b[1]<110').replace("   if n==47 and any(t in text for t in ['Жазамын:','көбейтемін:','Жауабын оқимын:']):k='I'\n",'')
s=s.replace(" # One expansion from fixed boxes", " # Keep the printed origin/center point beside single-letter geometry labels.\n for l in d['lines']:\n  if l['text'].strip() in ['O','О','M','М','A','А'] and l['bbox'][1]>400:\n   a,b,c,e=l['bbox'];out.append([max(0,int(a)-14),max(0,int(b)-8),min(w,int(c)+8),min(h,int(e)+14)])\n # One expansion from fixed boxes")
# Dark table borders and blank form boxes are meaningful, not removable scan dots.
needle=" for cx,cy,rr in circles:page.draw_circle"
pos=s.index(needle)
extra=""" # Recover thin dark form/table lines as vector strokes, excluding all known text/artwork.
 z=rgb.astype('int16');dark=((z.max(axis=2)<205)&(z.max(axis=2)-z.min(axis=2)<90)).astype('uint8')
 for l in d['lines']:
  if l['text'].strip():
   x,y,x1,y1=map(int,l['bbox']);dark[max(0,y-2):min(h,y1+2),max(0,x-2):min(w,x1+2)]=0
 for x,y,x1,y1 in protected:dark[y:y1,x:x1]=0
 for axis,ker in [('h',np.ones((1,20),np.uint8)),('v',np.ones((20,1),np.uint8))]:
  m=cv2.morphologyEx(dark,cv2.MORPH_OPEN,ker);cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in cs:
   x,y,ww,hh=cv2.boundingRect(c)
   if not ((axis=='h' and hh<=5 and ww>=20) or (axis=='v' and ww<=5 and hh>=20)):continue
   aa=(x,y+hh/2) if axis=='h' else (x+ww/2,y);bb=(x+ww,y+hh/2) if axis=='h' else (x+ww/2,y+hh)
   pix=rgb[y:y+hh,x:x+ww][dark[y:y+hh,x:x+ww]>0];col=tuple(float(v)/255 for v in np.median(pix,axis=0));page.draw_line(aa,bb,color=col,width=max(.75,min(1.5,hh if axis=='h' else ww)));grid_vectors+=1
"""
s=s[:pos]+extra+s[pos:];(p/'render_book.py').write_text(s)
s=(prev/'finish_pdf.py').read_text().replace('/workspace/workbook2019p2_ocr_work','/workspace/workbook2019p3_ocr_work').replace('original 2019 workbook part 2','original 2019 workbook part 3');(p/'finish_pdf.py').write_text(s)
q=json.loads((p/'source_profile.json').read_text());mapping={'source_pdf_sha256':q['sha256'],'source_type':'user_uploaded_original_2019_part3','large_print_supplements':False,'reviewer_type':'AI','human_confirmation':False,'visual_review_pages':list(range(1,94)),'notes':['93 full original pages viewed in24 source contact sheets','Single-page portrait scans; no spine splitting needed','Observed printed pagination continuous; cannot prove absolute publication completeness'],'pages':[{'pdf_page_number':n,'image':f'original/{n:03}.png','printed_page_label':str(n-1) if 4<=n<=92 else None,'source_pdf_page_number':n} for n in range(1,94)]}
(p/'review/page_source_mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2)+'\n')
print('Prepared exact pixel graphics',sum(map(len,g.values())),'and93-page source map')
