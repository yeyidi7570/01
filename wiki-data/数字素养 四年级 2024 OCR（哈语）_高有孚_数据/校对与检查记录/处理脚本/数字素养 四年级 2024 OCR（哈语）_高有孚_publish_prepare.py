"""Add this book using the repository's existing filename-preserving OCR contract."""
from pathlib import Path
import json,shutil,re
P=Path('/workspace/digital_literacy_work');R=Path('/workspace/github-delivery-01')
B='数字素养 四年级 2024 OCR（哈语）_高有孚';BOOK='digital-literacy-2024-kk-grade4-gaoyoufu'
D=Path('/workspace/digital_literacy_delivery/wiki-data')/BOOK;T=R/'wiki-data'/(B+'_数据')
assert not T.exists(),'Never replace a retained book'
tags={'raw':'原始OCR','final':'最终校对','round1':'第一轮校对','round2':'第二轮校对','layout':'版面分析'};mapping={}
for f in sorted(x for x in D.rglob('*') if x.is_file()):
 rel=f.relative_to(D).as_posix();parts=f.relative_to(D).parts
 if rel=='checksums.json':continue
 if rel in [x+'.json' for x in tags]:new=B+'_'+tags[f.stem]+'.json'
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
def cv(o):
 if isinstance(o,str):return mapping.get(o,o)
 if isinstance(o,list):return [cv(x) for x in o]
 if isinstance(o,dict):return {k:cv(v) for k,v in o.items()}
 return o
def write(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
for rel,new in mapping.items():
 src=D/rel;dest=T/new;dest.parent.mkdir(parents=True,exist_ok=True)
 if src.suffix=='.json':write(dest,cv(json.loads(src.read_text())))
 else:shutil.copy2(src,dest)
Q=T/'校对与检查记录'
for name in ['validation.json','render_audit.json','source_profile.json','pages_profile.json','final_adjudication.json']:
 if (P/name).exists():shutil.copy2(P/name,Q/(B+'_'+name))
for f in sorted((P/'review').iterdir()):
 if f.is_file() and f.suffix in ['.json','.log']:shutil.copy2(f,Q/(B+'_'+f.name))
for f in (P/'main_review').glob('*.json'):shutil.copy2(f,Q/(B+'_main_review_'+f.name))
for kind in ['raw','layout']:
 for f in (P/'tile_results'/kind).glob('*.json'):
  dest=Q/'分段原始模型结果'/kind/(B+'_'+f.name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
tilemap=[]
for j in json.loads((P/'review/tile_mapping.json').read_text()):
 j=dict(j);src=Path(j['path']);dest=T/'来源/识别分段'/(B+'_页'+src.name);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest);j['retained_image']=dest.relative_to(T).as_posix();tilemap.append(j)
write(Q/(B+'_分段与原页映射.json'),tilemap)
scripts=Q/'处理脚本';scripts.mkdir(exist_ok=True)
for f in P.glob('*.py'):shutil.copy2(f,scripts/(B+'_'+f.name))
for src,name in [('/workspace/math2023p2_work/rebuild.py','renderer_geometry.py'),('/workspace/ocr_work/rebuild.py','renderer_fonts.py')]:shutil.copy2(src,scripts/(B+'_'+name))
runtime=scripts/(B+'_ocr_runtime');runtime.mkdir()
for f in (R/'.agents/skills/textbook-ocr/scripts').glob('*.py'):shutil.copy2(f,runtime/f.name)
shutil.copy2(Path('/workspace/output')/(B+'_OCR.pdf'),R/(B+'_OCR.pdf'))
wpath=T/(B+'_Wiki.json');w=json.loads(wpath.read_text());w['corrected_pdf']['path']='../../'+B+'_OCR.pdf';w['provenance']['final_authority']='逐页数据/最终校对/'+B+'_页NNN_最终校对.json';w['provenance']['source_kind']='static electronic-textbook long-page captures; no book-spine spread';w['provenance']['prior_native_ocr_status']='Archived Tesseract text layer, not used as final authority';write(wpath,w)
cpath=R/'wiki-data/catalog.json';c=json.loads(cpath.read_text());assert all(z['book_id']!=BOOK for z in c['books'])
c['books'].append({'book_id':BOOK,'source_filename':B+'.pdf','pages':38,'wiki_json':T.name+'/'+B+'_Wiki.json','raw_json':T.name+'/'+B+'_原始OCR.json','final_json':T.name+'/'+B+'_最终校对.json','source_pdf_sha256':w['source_pdf']['sha256'],**w['validation'],'directory':T.name,'original_basename':B});write(cpath,c)
rpath=R/'wiki-data/README.md';txt=rpath.read_text();txt=re.sub(r'本目录包含 \d+ 份教材共 \d+ 页',f"本目录包含 {len(c['books'])} 份教材共 {sum(z['pages'] for z in c['books'])} 页",txt,count=1);txt=txt.replace('\n## 每份教材中的文件','\n| `'+T.name+'` | '+B+' | 38 |\n\n## 每份教材中的文件',1)
txt+='\n## 数字素养四年级（哈语，高有孚标识）\n\n`'+T.name+'` 保留 Drive 原文件名“数字素养 四年级 2024 OCR（哈语）”的全部信息，并附用户提供的“高有孚”标识；该标识不作为已核实的出版社结论。38 个 PDF 页为高度不同的电子教材静态截图，按实际 1800 像素宽度完整留存；211 个重叠识别分段映射回原页，不重新分页。正文采用 PP-OCRv5 西里尔识别，PP-DocLayout-S 候选版面，完成两轮全新 Agent 独立看图校对和主审裁决。保留旧 Tesseract 文字层、新原始 OCR、最终文本及所有校对/来源记录，AI 复核不代表教师人工确认。原视频窗口和交互操作在 PDF 中是静态内容；MathJax 遮挡及极小界面字保持待核。局部软件截图、图片和图形操作数保留原图；正常正文为真实文本对象，字体及渐变背景为近似重建。根目录 `'+B+'_OCR.pdf` 可搜索复制。两份 PDF 使用 Git LFS。本阶段未创建语义模块、KLP 或解答。\n';rpath.write_text(txt)
print('prepared',T,'catalog books',len(c['books']))
