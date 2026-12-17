from pathlib import Path
import subprocess,json,hashlib,urllib.request,urllib.parse
p=Path('/workspace/workbook2019ru3_ocr_work');repo=Path('/workspace/workbook2019_publish_repo')
a=json.loads((p/'publication_preflight.json').read_text()); c=json.loads((p/'publication_commit.json').read_text())['commit']
def api(path):return json.loads(subprocess.check_output(['gh','api','repos/yeyidi7570/01/'+path]))
commit=api('git/commits/'+c)
root=api('git/trees/'+commit['tree']['sha']);assert not root.get('truncated')
by={x['path']:x for x in root['tree']};pdf=by[a['pdf']]
wiki=api('git/trees/'+by['wiki-data']['sha']);assert not wiki.get('truncated');dsname=a['dataset_path'].split('/',1)[1];d=next(x for x in wiki['tree'] if x['path']==dsname)
remote=api('git/trees/'+d['sha']+'?recursive=1');assert not remote.get('truncated')
blobs={x['path']:x for x in remote['tree'] if x['type']=='blob'};local=repo/a['dataset_path'];fs={f.relative_to(local).as_posix():f for f in local.rglob('*') if f.is_file()}
assert set(blobs)==set(fs)
def blob(f):
 data=f.read_bytes();return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
for name,f in fs.items():assert blobs[name]['sha']==blob(f) and blobs[name]['size']==f.stat().st_size,name
assert pdf['sha']==blob(repo/a['pdf'])
url='https://raw.githubusercontent.com/yeyidi7570/01/'+c+'/'+urllib.parse.quote(a['pdf'],safe='')
h=hashlib.sha256();n=0
with urllib.request.urlopen(url,timeout=120) as response:
 while True:
  chunk=response.read(1024*1024)
  if not chunk:break
  h.update(chunk);n+=len(chunk)
v=json.loads((p/'review/pdf_validation.json').read_text());assert h.hexdigest()==v['sha256'] and n==v['bytes']
head=api('git/ref/heads/main')['object']['sha']
report={'commit':c,'main_head':head,'dataset_files_verified':len(fs),'all_remote_git_blob_hashes_and_sizes_match':True,'pdf_downloaded_bytes':n,'pdf_download_sha256':h.hexdigest(),'pdf_download_sha256_match':True,'release_created':False,'existing_data_modified':False,'pdf_url':url,'dataset_url':'https://github.com/yeyidi7570/01/tree/'+c+'/'+urllib.parse.quote(a['dataset_path'],safe='/'),'commit_url':'https://github.com/yeyidi7570/01/commit/'+c}
(p/'remote_verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
