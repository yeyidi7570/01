"""Export the existing five-container OCR contract with PDF/visual evidence.
Creates a new compatibility view for a selected final revision; never edits source work.
"""
import argparse,shutil,sys,subprocess
from pathlib import Path
from PIL import Image
from delivery_common import *

def main(a):
 w=Path(a.work).resolve();run=Path(a.run_dir).resolve();q=read(w/'source_profile.json');r=read(run/'pdf_validation.json');v=read(run/'visual_validation.json');ns=q['processed_pdf_pages'];require(r['processed_pdf_pages']==ns and v['pdf_sha256']==r['sha256'],'PDF scope or visual evidence mismatch')
 require(set(v['source_pages_directly_viewed'])==set(ns) and set(v['rebuilt_pages_directly_viewed'])==set(ns),'Incomplete visual declaration')
 require(sha(r['pdf_path'])==r['sha256'],'PDF changed');cfg=read(read(run/'render_plan.json')['config']);final=Path(a.final_dir);final=final if final.is_absolute() else w/final
 for n in ns:require(canonical(read(final/f'{n:03}.json'))==r['final_page_object_sha256'][str(n)],'Wrong final revision')
 skill_root=Path(__file__).resolve().parent.parent
 assembly=Path(a.assembly_dir).resolve();require(skill_root!=assembly and skill_root not in assembly.parents,'Assembly must be outside installed Skill to avoid recursive archiving');require(not assembly.exists(),'Existing assembly retained');require(assembly!=w and w not in assembly.parents,'Assembly must be outside work');assembly.mkdir(parents=True);view=assembly/'export_view';view.mkdir()
 for name in ['original','raw','layout','round1','round2','source_profile.json','pages_profile.json']:(view/name).symlink_to(w/name,target_is_directory=(w/name).is_dir())
 (view/'final').symlink_to(final,target_is_directory=True);review=view/'review'
 if (w/'review').exists():shutil.copytree(w/'review',review,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 else:review.mkdir()
 evidence=review/'retained_history/delivery_v2';evidence.mkdir(parents=True,exist_ok=False)
 for name in ['render_plan.json','pdf_validation.json','visual_validation.json']:shutil.copy2(run/name,evidence/name)
 shutil.copy2(read(run/'render_plan.json')['config'],evidence/'render_config.json')
 shutil.copytree(run/'inspection',evidence/'inspection')
 if (run/'rebuilt_pages').exists():
  (evidence/'rebuilt_page_statistics').mkdir()
  for f in (run/'rebuilt_pages').glob('*.json'):shutil.copy2(f,evidence/'rebuilt_page_statistics'/f.name)
 skill=Path(__file__).resolve().parent.parent;shutil.copytree(skill,evidence/'used_skill',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 if a.source_mapping:mapping=read(a.source_mapping)
 else:
  mapping={'source_pdf_sha256':q['sha256'],'source_pdf_pages':q['pages'],'pages':[]}
  for n in ns:
   im=w/'original'/f'{n:03}.png';width,height=Image.open(im).size
   mapping['pages'].append({'pdf_page_number':n,'printed_page_number':cfg.get('printed_page_numbers',{}).get(str(n)),'role':cfg.get('page_roles',{}).get(str(n),'unclassified'),'original_image':f"来源/页面/{q['book']}_页{n:03}.png",'image_size':[width,height],'image_sha256':sha(im),'printed_page_verification':'Only explicitly supplied source-verified labels; null is unresolved, never inferred from PDF index.'})
 put(evidence/'source_mapping.json',mapping)
 from ocr import export
 export(argparse.Namespace(work=str(view),output=a.output_dir))
 ds=Path(a.output_dir).resolve()/(q['book']+'_数据');shutil.copy2(evidence/'source_mapping.json',ds/'来源映射.json')
 if a.readme:shutil.copy2(a.readme,ds/'README.md')
 else:(ds/'README.md').write_text(f"# {q['book']}\n\n原始PDF、完整页图、五类OCR容器和逐页数据沿用既有格式。\nPDF页码一基，印刷页另记。实际处理PDF页：{','.join(map(str,ns))}。\n重建PDF：{q['book']}_OCR.pdf，SHA-256：{r['sha256']}。\nAI校对不等于人工确认；复杂数学、微小文字及字体排版仍须参见待核记录。\n来源映射.json连接原图、页码与数据。校对与检查记录包含模型、轮次、主审、运行记录及本次交付脚本。\n本数据不包含语义切题、KLP或答案。\n")
 index=ds/(q['book']+'_checksums.json');index.unlink() # Newly created export only; original dataset is never passed here.
 put(index,{'algorithm':'sha256','files':[{'path':name,'bytes':f.stat().st_size,'sha256':sha(f)} for name,f in files(ds).items()]})
 from publish_github import dataset_check
 dataset_check(ds,Path(r['pdf_path']),r,v)
 print('Complete local delivery dataset validated:',ds)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ['work','run-dir','assembly-dir','output-dir']:p.add_argument('--'+k,required=True)
 p.add_argument('--final-dir',default='final');p.add_argument('--source-mapping');p.add_argument('--readme');main(p.parse_args())
