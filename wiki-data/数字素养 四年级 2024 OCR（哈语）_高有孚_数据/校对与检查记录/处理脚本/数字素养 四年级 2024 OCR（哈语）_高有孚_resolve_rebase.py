from pathlib import Path
import subprocess,json,re,shutil
R=Path('/workspace/github-delivery-01');P=Path('/workspace/digital_literacy_work');B='数字素养 四年级 2024 OCR（哈语）_高有孚';BOOK='digital-literacy-2024-kk-grade4-gaoyoufu';old='244841059c14bcc1dc4c5a9bb2aedac3a9695d32';base=subprocess.check_output(['git','rev-parse','origin/main'],cwd=R).decode().strip()
def show(ref,path):return subprocess.check_output(['git','show',ref+':'+path],cwd=R).decode()
c=json.loads(show(base,'wiki-data/catalog.json'));ours=json.loads(show(old,'wiki-data/catalog.json'));entry=next(b for b in ours['books'] if b['book_id']==BOOK);assert all(b['book_id']!=BOOK for b in c['books']);c['books'].append(entry);(R/'wiki-data/catalog.json').write_text(json.dumps(c,ensure_ascii=False,indent=2)+'\n')
a=show(base,'.gitattributes');original=set(show('521a42bb6e9c900afb11e35c61f4adb74f7fbb91','.gitattributes').splitlines());extra=[z for z in show(old,'.gitattributes').splitlines() if z not in original];assert len(extra)==2;(R/'.gitattributes').write_text(a.rstrip()+'\n'+'\n'.join(z for z in extra if z not in a.splitlines())+'\n')
s=show(base,'wiki-data/README.md');s=re.sub(r'本目录包含 \d+ 份教材共 \d+ 页',f"本目录包含 {len(c['books'])} 份教材共 {sum(b['pages'] for b in c['books'])} 页",s,count=1);s=s.replace('\n## 每份教材中的文件','\n| `'+B+'_数据` | '+B+' | 38 |\n\n## 每份教材中的文件',1);heading='## 数字素养四年级（哈语，高有孚标识）';s+='\n'+heading+show(old,'wiki-data/README.md').split(heading,1)[1];(R/'wiki-data/README.md').write_text(s)
shutil.copy2(Path('/workspace/output')/(B+'_OCR.pdf'),R/(B+'_OCR.pdf'));shutil.copy2(P/'source'/(B+'.pdf'),R/'wiki-data'/(B+'_数据')/'来源'/(B+'.pdf'))
p=P/'validate_delivery.py';v=p.read_text().replace('521a42bb6e9c900afb11e35c61f4adb74f7fbb91:wiki-data/catalog.json',base+':wiki-data/catalog.json');p.write_text(v)
p=P/'review/process_completion.json';d=json.loads(p.read_text());d['publication_sync']={'initial_push_rejected':'Remote advanced; no force push used.','remote_base':base,'merged_catalog_books':len(c['books']),'existing_remote_catalog_objects_preserved':True,'conflicts_resolved':['.gitattributes','wiki-data/README.md','wiki-data/catalog.json']};p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
Q=R/'wiki-data'/(B+'_数据')/'校对与检查记录';shutil.copy2(p,Q/(B+'_'+p.name))
for n in ['resolve_rebase.py','validate_delivery.py']:shutil.copy2(P/n,Q/'处理脚本'/(B+'_'+n))
print('preserved remote',base,'books',len(c['books']))
