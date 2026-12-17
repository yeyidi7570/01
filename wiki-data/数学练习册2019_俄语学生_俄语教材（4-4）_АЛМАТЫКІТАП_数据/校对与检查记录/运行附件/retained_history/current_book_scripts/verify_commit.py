from pathlib import Path
import json,hashlib,subprocess
p=Path('/workspace/workbook2019ru4_ocr_work');repo=Path('/workspace/workbook2019_publish_repo');a=json.loads((p/'publication_preflight.json').read_text());c=json.loads((p/'publication_commit.json').read_text())['commit']
x=subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','-l','-z',c,'--',a['pdf'],a['dataset_path']]);count=0
for item in x.split(b'\0'):
 if not item:continue
 meta,path=item.split(b'\t');mode,kind,sha,size=meta.split();f=repo/path.decode();data=f.read_bytes();assert kind==b'blob' and int(size)==len(data)
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha.decode();count+=1
assert count==a['dataset_files']+1
r={'commit':c,'files_verified':count,'all_git_blobs_match_local_bytes':True};(p/'local_commit_verification.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
