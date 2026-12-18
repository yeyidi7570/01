from pathlib import Path
import json,shutil
p=Path('/workspace/speech2018_ocr_work');source=Path('/workspace/skill_releases/textbook-ocr-v2/textbook-ocr');skill=p/'used_skill';assert not skill.exists();shutil.copytree(source,skill,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
styles={}
for f in sorted((p/'review').glob('styles_a*.json')):
 for n,ls in json.loads(f.read_text()).items():
  key=str(int(n));assert key not in styles;styles[key]=ls
# Direct full-source inspection: title/preliminaries use sans; narrative uses serif.
for n in [3,4,5,81,82]:
 final=json.loads((p/'final'/f'{n:03}.json').read_text())
 for l in final['lines']:
  if l['text'].strip():styles.setdefault(str(n),{}).setdefault(l['id'],'SR')
for l in json.loads((p/'final/003.json').read_text())['lines']:
 if l['text'].strip():styles['3'][l['id']]='SR'
styles['3']['1']='SR'
# Checked graphic source coordinates belong only to this book.
q=json.loads((p/'source_profile.json').read_text());g=json.loads((p/'review/source_graphics_selected.json').read_text());exact={}
# Preserve actual mixed-type printed text, never reconstruct emphasis by meaning.
for n,needle in [(13,'Әдебиетте'),(55,'шұбат'),(75,'Шалқар'),(78,'Сен қандай')]:
 d=json.loads((p/'final'/f'{n:03}.json').read_text())
 for l in d['lines']:
  if needle in l['text']:
   b=l['bbox'];exact.setdefault(str(n),[]).append([max(0,int(b[0])-3),max(0,int(b[1])-3),min(1168,int(b[2])+3),min(1639,int(b[3])+3)])
cleanup={}
for n in range(3,83):
 candidate=[[0,0,25,1639],[1140,0,1168,1639],[1100,0,1140,450]]
 if n==56:candidate.append([1095,1140,1168,1639])
 d=json.loads((p/'final'/f'{n:03}.json').read_text())
 def overlaps(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
 cleanup[str(n)]=[b for b in candidate if not any(l['text'].strip() and overlaps(l['bbox'],b)>0 for l in d['lines'])]
line_order={}
for n,lo,hi,split in [(23,1200,1550,590),(24,300,1000,590),(25,0,520,590),(61,430,1120,610),(70,1430,1540,770),(72,850,1340,570)]:
 d=json.loads((p/'final'/f'{n:03}.json').read_text());ls=[l for l in d['lines'] if l['text'].strip()];before=[];left=[];right=[];after=[]
 for l in ls:
  b=l['bbox'];cy=(b[1]+b[3])/2
  (before if cy<lo else after if cy>=hi else left if (b[0]+b[2])/2<split else right).append(l)
 seq=sorted(before,key=lambda z:(round(z['bbox'][1]/7),z['bbox'][0]))+sorted(left,key=lambda z:(round(z['bbox'][1]/7),z['bbox'][0]))+sorted(right,key=lambda z:(round(z['bbox'][1]/7),z['bbox'][0]))+sorted(after,key=lambda z:(round(z['bbox'][1]/7),z['bbox'][0]));line_order[str(n)]=[z['id'] for z in seq]
cfg={'config_version':'textbook-ocr-render/2; source-specific speech2018 adaptation','book_id':q['book_id'],'source_pdf_sha256':q['sha256'],'source_pages_reviewed':list(range(1,85)),'source_graphics':g,'exact_text_crops':exact,'empty_selector_circles':{},'source_strips':{},'full_page_image_pages':[1,84],'font_paths':{},'font_overrides':styles,'max_font_size_px':110,'edge_cleanup_px':2,'blank_pages':[2,83],'cleanup_regions':cleanup,'line_order':line_order,'printed_page_numbers':{str(n):n-2 for n in range(6,82)},'page_roles':{'1':'front_cover','2':'blank_endpaper','3':'title','4':'copyright','5':'epigraph','81':'contents','82':'colophon','83':'blank_endpaper','84':'back_cover_advertising'},'notes':['All84 full originals directly inspected; two blank endpapers retained.','Only confirmed visible printed4–79 mapped. Unprinted preliminaries/colophon remain null.','Original typography/poetry/blank answers preserved. Raw/final/source IDs unchanged by reading-order rendering.','Local cleanup only outside active final text, measured scanning-edge artifacts; original PNG files never modified.','Two-column poetry and side-by-side materials use explicitly source-reviewed PDF text creation order.']}
(p/'render_config.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
# Local adaptation of the packaged engine; preserve the untouched released Skill above as provenance copy outside work.
f=skill/'scripts/rebuild_engine.py';s=f.read_text().replace("d=json.loads((FINAL/f'{n:03}.json').read_text());rgb=np.array(Image.open(WORK/'original'/f'{n:03}.png').convert('RGB'));h,w=rgb.shape[:2];protected=regions(n,w,h,d);samples=[];removal=np.zeros((h,w),np.uint8)","d=json.loads((FINAL/f'{n:03}.json').read_text());rgb=np.array(Image.open(WORK/'original'/f'{n:03}.png').convert('RGB'));h,w=rgb.shape[:2]\n if n in CFG.get('blank_pages',[]):\n  assert not any(l['text'].strip() for l in d['lines']);rgb[:]=255\n for x,y,x1,y1 in CFG.get('cleanup_regions',{}).get(str(n),[]):rgb[y:y1,x:x1]=255\n protected=regions(n,w,h,d);samples=[];removal=np.zeros((h,w),np.uint8)")
s=s.replace(" for l in order([x for x in d['lines'] if x['text'].strip()]):", " reading=CFG.get('line_order',{}).get(str(n),[]);rank={ident:i for i,ident in enumerate(reading)}\n active=[x for x in d['lines'] if x['text'].strip()]\n for l in (sorted(active,key=lambda z:rank[z['id']]) if reading else order(active)):")
assert "CFG.get('blank_pages'" in s and 'reading=CFG' in s;f.write_text(s)
print('Source-specific config, typography,6 reading-order regions and noise cleanup prepared.')
