from pathlib import Path
import json,shutil,hashlib,re,subprocess,os
p=Path('/workspace/workbook2019p2_ocr_work');r=Path('/workspace/workbook2019_ocr_restore');repo=Path('/workspace/workbook2019_publish_repo')
b=json.loads((p/'source_profile.json').read_text())['book']; ds=Path('/workspace/workbook2019p2_delivery')/(b+'_数据')
shutil.copy2(p/'dataset_README.md',ds/'README.md');shutil.copy2(p/'review/page_source_mapping.json',ds/'来源映射.json')
check=ds/(b+'_checksums.json')
files=[{'path':f.relative_to(ds).as_posix(),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in sorted(ds.rglob('*')) if f.is_file() and f!=check]
check.write_text(json.dumps({'algorithm':'sha256','files':files},ensure_ascii=False,indent=2)+'\n')
for item in files:
 f=ds/item['path'];assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256']
for tag in ['原始OCR','第一轮校对','第二轮校对','最终校对','版面分析']:
 x=json.loads((ds/(b+'_'+tag+'.json')).read_text());assert len(x['pages'])==85
assert len(list((ds/'来源/页面').glob('*.png')))==85
patterns=[rb'gh[pousr]_[A-Za-z0-9]{25,}',rb'github_pat_[A-Za-z0-9_]{25,}',rb'AKIA[0-9A-Z]{16}',rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',rb'sk-(?:proj-)?[A-Za-z0-9_-]{30,}']
sus=[]
for f in ds.rglob('*'):
 if f.is_file() and f.suffix in ['.json','.py','.log','.md','.txt']:
  data=f.read_bytes()
  if any(re.search(pat,data) for pat in patterns):sus.append(str(f.relative_to(ds)))
assert not sus, 'Potential credentials in '+repr(sus)
assert not (repo/'wiki-data'/ds.name).exists()
(repo/'wiki-data').mkdir(exist_ok=True)
shutil.copytree(ds,repo/'wiki-data'/ds.name)
pdf=Path('/workspace/output')/(b+'_OCR.pdf');assert not (repo/pdf.name).exists();shutil.copy2(pdf,repo/pdf.name)
audit={'dataset_files':len(files)+1,'dataset_bytes':sum(x['bytes'] for x in files)+check.stat().st_size,'pdf':pdf.name,'pdf_bytes':pdf.stat().st_size,'dataset_path':'wiki-data/'+ds.name,'credential_pattern_check':'passed; does not prove absence of every possible sensitive value','checksums':'all verified'}
(p/'publication_preflight.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');print(json.dumps(audit,ensure_ascii=False))
