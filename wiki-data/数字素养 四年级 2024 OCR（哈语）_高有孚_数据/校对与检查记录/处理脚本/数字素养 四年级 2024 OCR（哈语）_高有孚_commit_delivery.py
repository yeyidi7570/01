from pathlib import Path
import subprocess,json
R=Path('/workspace/github-delivery-01');B='数字素养 四年级 2024 OCR（哈语）_高有孚';D='wiki-data/'+B+'_数据';pdf=B+'_OCR.pdf'
def run(args,**kw):return subprocess.run(args,cwd=R,check=True,**kw)
run(['git','lfs','track',pdf,D+'/来源/'+B+'.pdf'])
run(['git','add','--','.gitattributes','wiki-data/README.md','wiki-data/catalog.json',D,pdf])
paths=subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=R).decode().split('\0');paths=[p for p in paths if p];allowed={'.gitattributes','wiki-data/README.md','wiki-data/catalog.json',pdf};assert all(p in allowed or p.startswith(D+'/') for p in paths),paths
run(['git','diff','--cached','--check'],stdout=subprocess.DEVNULL)
run(['git','commit','--quiet','-m','Add Kazakh grade 4 digital literacy OCR with source pages and independent reviews'])
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip();Path('/workspace/digital_literacy_work/review/git_commit.txt').write_text(commit+'\n');print('COMMIT',commit,'FILES',len(paths),flush=True)
run(['git','push','origin','main'])
print('PUSHED',commit,flush=True)
