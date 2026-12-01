"""Publish only this new book into the existing filename-preserving data tree."""
from pathlib import Path
import json, shutil, hashlib, re
P=Path('/workspace/mathru2026p1_work')
R=Path('/workspace/github-delivery-01')
D=Path('/workspace/mathru2026p1_delivery/wiki-data/math-2026-ru-student-grade4-part1-almatykitap')
B='数学2026_俄语学生_俄语教材（4-1）_АЛМАТЫКІТАП'
BOOK='math-2026-ru-student-grade4-part1-almatykitap'
T=R/'wiki-data'/(B+'_数据')
assert not T.exists(), 'Never overwrite an existing dataset'
tags={'raw':'原始OCR','final':'最终校对','round1':'第一轮校对','round2':'第二轮校对','layout':'版面分析'}
mapping={}
for f in sorted(x for x in D.rglob('*') if x.is_file()):
 rel=f.relative_to(D).as_posix(); parts=f.relative_to(D).parts
 if rel=='checksums.json':continue
 if rel in [x+'.json' for x in tags]: new=B+'_'+tags[f.stem]+'.json'
 elif rel=='wiki.json':new=B+'_Wiki.json'
 elif parts[0]=='archive':new='逐页数据/'+tags[parts[1]]+'/'+B+'_页'+f.stem+'_'+tags[parts[1]]+'.json'
 elif rel.startswith('source/pages/'):new='来源/页面/'+B+'_页'+f.stem+'.png'
 elif rel.startswith('source/pdf-text/'):new='来源/原PDF文字层/'+B+'_页'+f.name
 elif parts[0]=='source':new='来源/'+f.name
 elif rel.startswith('assets/layout-crops/'):new='图片/版面裁剪/'+B+'_'+f.name
 elif rel.startswith('assets/pdf-images/'):new='图片/PDF插图/'+B+'_'+f.name
 elif parts[0]=='review':new='校对与检查记录/'+B+'_'+f.name
 else:new=B+'_'+f.name
 mapping[rel]=new
def convert(x):
 if isinstance(x,str):return mapping.get(x,x)
 if isinstance(x,list):return [convert(i) for i in x]
 if isinstance(x,dict):return {k:convert(v) for k,v in x.items()}
 return x
def write(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
for rel,new in mapping.items():
 f=D/rel;t=T/new;t.parent.mkdir(parents=True,exist_ok=True)
 if f.suffix=='.json':write(t,convert(json.loads(f.read_text())))
 else:shutil.copy2(f,t)
Q=T/'校对与检查记录'
for name in ['validation.json','render_audit.json','source_profile.json','pages_profile.json','source_inspection.json','final_adjudication.json','final_revision2_adjudication.json','final_revision3_adjudication.json']:
 shutil.copy2(P/name,Q/(B+'_'+name))
for f in sorted((P/'review').iterdir()):
 if f.is_file() and f.suffix in ['.json','.log']:
  shutil.copy2(f,Q/(B+'_'+f.name))
for f in sorted((P/'main_review').glob('*.json')):
 shutil.copy2(f,Q/(B+'_main_review_'+f.name))
S=Q/'处理脚本';S.mkdir(exist_ok=True)
for f in P.glob('*.py'):shutil.copy2(f,S/(B+'_'+f.name))
for src,name in [('/workspace/math2023p2_work/rebuild.py','renderer_geometry.py'),('/workspace/ocr_work/rebuild.py','renderer_fonts.py')]:shutil.copy2(src,S/(B+'_'+name))
# Archive exactly the executable runtime that was used, without committing the local Skill package.
runtime=S/(B+'_ocr_runtime');runtime.mkdir()
for f in (R/'.agents/skills/textbook-ocr/scripts').glob('*.py'):shutil.copy2(f,runtime/f.name)
for version in ['final_revision1','final_revision2']:
 for f in (P/'review/versions'/version).glob('*.json'):
  dest=Q/'历史候选'/version/(B+'_页'+f.name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
shutil.copy2(Path('/workspace/output')/(B+'_OCR.pdf'),R/(B+'_OCR.pdf'))
wpath=T/(B+'_Wiki.json');w=json.loads(wpath.read_text())
w['corrected_pdf']['path']='../../'+B+'_OCR.pdf'
w['provenance']['final_authority']='逐页数据/最终校对/'+B+'_页NNN_最终校对.json'
write(wpath,w)
cpath=R/'wiki-data/catalog.json';c=json.loads(cpath.read_text())
assert all(z['book_id']!=BOOK for z in c['books'])
c['books'].append({'book_id':BOOK,'source_filename':B+'.pdf','pages':172,'wiki_json':T.name+'/'+B+'_Wiki.json','raw_json':T.name+'/'+B+'_原始OCR.json','final_json':T.name+'/'+B+'_最终校对.json','source_pdf_sha256':w['source_pdf']['sha256'],**w['validation'],'directory':T.name,'original_basename':B})
write(cpath,c)
rpath=R/'wiki-data/README.md';txt=rpath.read_text()
txt=re.sub(r'本目录包含 \d+ 份教材共 \d+ 页',f"本目录包含 {len(c['books'])} 份教材共 {sum(z['pages'] for z in c['books'])} 页",txt,count=1)
txt=txt.replace('\n## 每份教材中的文件','\n| `'+T.name+'` | '+B+' | 172 |\n\n## 每份教材中的文件',1)
txt+='\n## 新增俄语教材（2026 年，第一册）\n\n`'+T.name+'`：172 页，正文语言 `ru-Cyrl`，出版说明包含 `kk-Cyrl`。原始 PDF、172 张完整源页图、原始 OCR、两轮全新 Agent 独立看图校对、主审裁决、最终文本和模型版面候选均保留。两轮及主审均为 AI 复核，不代表教师人工验收。原文件名完整保留，重建 PDF 位于根目录 `'+B+'_OCR.pdf`。源 PDF 和 OCR PDF 使用 Git LFS。复杂数学及必要图表保留局部原图和可搜索转录，复制不能保证二维排版；极小字疑点见校对记录。空白填写区保持空白。本次未创建语义模块、KLP 或解答。\n'
rpath.write_text(txt)
print(T)
print('catalog',len(c['books']),sum(z['pages'] for z in c['books']))
