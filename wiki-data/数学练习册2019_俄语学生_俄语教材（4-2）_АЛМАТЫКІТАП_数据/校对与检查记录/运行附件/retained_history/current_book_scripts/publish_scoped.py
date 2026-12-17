from pathlib import Path
import subprocess,json,os
p=Path('/workspace/workbook2019ru2_ocr_work');repo=Path('/workspace/workbook2019_publish_repo');a=json.loads((p/'publication_preflight.json').read_text())
env=dict(os.environ,GIT_INDEX_FILE='/workspace/workbook2019ru2_publish_safe.index')
def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],env=env).decode().strip()
base=git('rev-parse','origin/main')
assert not git('ls-tree',base,'--',a['pdf'],a['dataset_path'])
git('read-tree',base)
git('add','--',a['pdf'],a['dataset_path'])
z=subprocess.check_output(['git','-C',str(repo),'diff','--cached','--name-status','-z',base],env=env).decode().split('\0');z=z[:-1]
assert len(z)%2==0
changes=list(zip(z[::2],z[1::2]));assert len(changes)==a['dataset_files']+1
assert all(s=='A' and (f==a['pdf'] or f.startswith(a['dataset_path']+'/')) for s,f in changes)
tree=git('write-tree','--missing-ok');commit=git('commit-tree',tree,'-p',base,'-m','Archive complete 85-page 2019 Russian math workbook part2 OCR and independent reviews')
record={'base':base,'commit':commit,'new_files':len(changes),'only_additions':True,'paths':[a['pdf'],a['dataset_path']]}
(p/'publication_commit.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');print(json.dumps(record,ensure_ascii=False))
