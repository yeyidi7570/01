"""Additive GitHub textbook delivery, adapted from the executed RU4 scripts.
Prepare/commit/push/verify are deliberately separate. No force-push, Release or Wiki edit.
"""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile,urllib.parse,urllib.request
from pathlib import Path
from delivery_common import *

LIMIT=100*1024*1024

def git(repo,*args,env=None):return subprocess.check_output(['git','-C',str(repo),*args],env=env).decode().strip()
def validate_repository(s):require(bool(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',s)),'Expected owner/repository');return s

def check_origin(repo,repository):
 u=git(repo,'remote','get-url','origin').rstrip('/');u=u[:-4] if u.endswith('.git') else u
 require(u in ['https://github.com/'+repository,'git@github.com:'+repository,'ssh://git@github.com/'+repository],'origin differs from explicitly requested repository')

def blob(p):
 h=hashlib.sha1();h.update(b'blob '+str(p.stat().st_size).encode()+b'\0')
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()

def dataset_check(ds,pdf,report,visual):
 require(ds.name.endswith('_数据'),'Use existing <full book name>_数据 directory');book=ds.name[:-3];require(pdf.name==book+'_OCR.pdf','PDF must preserve full book filename and add _OCR')
 require(not pdf.is_symlink() and sha(pdf)==report['sha256'] and pdf.stat().st_size==report['bytes'],'PDF differs from validated file')
 require(report['all_original_page_sizes_preserved'] and report['all_pages_rendered'] and not report['copy_line_mismatches'] and not report['unexpected_full_page_body_images'],'PDF program checks incomplete')
 require(report['fonts'] and all(z['embedded'] for z in report['fonts']),'Embedded fonts not verified')
 ns=report['processed_pdf_pages'];require(visual['pdf_sha256']==report['sha256'] and set(visual['source_pages_directly_viewed'])==set(ns) and set(visual['rebuilt_pages_directly_viewed'])==set(ns),'Visual declaration absent or for another PDF')
 fs=files(ds);index=book+'_checksums.json';checks=read(ds/index);expected={x['path']:x for x in checks['files']};require(set(expected)==set(fs)-{index},'Checksum manifest incomplete or has extra stale files')
 for name,x in expected.items():
  safe_relative(name);f=fs[name];require(f.stat().st_size==x['bytes'] and sha(f)==x['sha256'],'Dataset checksum mismatch: '+name)
 for tag in ['原始OCR','第一轮校对','第二轮校对','最终校对','版面分析']:
  d=read(ds/(book+'_'+tag+'.json'));require([z['page'] if 'page' in z else z.get('page_number') for z in d['pages']]==ns if tag!='版面分析' else len(d['pages'])==len(ns),'Page scope mismatch: '+tag)
 final=read(ds/(book+'_最终校对.json'));require(all(canonical(z)==report['final_page_object_sha256'][str(z['page'])] for z in final['pages']),'PDF and exported final OCR are different revisions')
 mapping=read(ds/'来源映射.json');mp={z['pdf_page_number']:z for z in mapping['pages']};require(set(ns)<=set(mp),'Incomplete source mapping')
 for n in ns:
  item=mp[n];safe_relative(item['original_image']);f=ds/item['original_image'];require(f.is_file() and sha(f)==report['source_image_sha256'][str(n)]==item['image_sha256'],'Source PNG changed/missing')
 require(mapping['source_pdf_sha256']==report['source_pdf_sha256'],'Source PDF mapping mismatch');require(sha(ds/'来源'/(book+'.pdf'))==report['source_pdf_sha256'],'Original source PDF mismatch')
 secret_scan(fs);return book,fs

def prepare(a):
 repo=Path(a.repo).resolve();repository=validate_repository(a.repository);check_origin(repo,repository);require(a.branch and not a.branch.startswith('-'),'Unsafe branch');git(repo,'check-ref-format','refs/heads/'+a.branch)
 ds=Path(a.dataset).resolve();pdf=Path(a.pdf).resolve();report=read(a.pdf_report);visual=read(a.visual_report);book,fs=dataset_check(ds,pdf,report,visual)
 require(all(f.stat().st_size<LIMIT for f in [pdf,*fs.values()]),'A file meets/exceeds GitHub100MiB cap; stop and adapt losslessly, never discard source or silently switch delivery backend')
 target='wiki-data/'+ds.name;safe_relative(target);base=git(repo,'rev-parse','origin/'+a.branch);require(not git(repo,'ls-tree',base,'--',pdf.name,target),'Book already exists remotely; no overwrite')
 require(not (repo/target).exists() and not (repo/pdf.name).exists(),'Destination exists locally; preserve it and investigate')
 record=Path(a.record_dir).resolve();require(not record.exists(),'Use new record directory');record.mkdir(parents=True)
 shutil.copytree(ds,repo/target);shutil.copy2(pdf,repo/pdf.name)
 snapshots={pdf.name:{'bytes':pdf.stat().st_size,'sha256':sha(pdf),'git_blob_sha1':blob(pdf)}}
 snapshots.update({target+'/'+name:{'bytes':f.stat().st_size,'sha256':sha(f),'git_blob_sha1':blob(f)} for name,f in fs.items()})
 for name,h in snapshots.items():require(sha(repo/name)==h['sha256'],'Copied snapshot differs')
 put(record/'preflight.json',{'repository':repository,'repo':str(repo),'branch':a.branch,'base_at_prepare':base,'pdf':pdf.name,'dataset_path':target,'dataset_files':len(fs),'source_pdf_sha256':report['source_pdf_sha256'],'pdf_sha256':report['sha256'],'pdf_bytes':report['bytes'],'files':snapshots,'checksums':'all verified','credential_pattern_check':'passed; pattern checks are limited; unexpected sensitive data requires stop','pdf_report_path':str(Path(a.pdf_report).resolve()),'visual_report_path':str(Path(a.visual_report).resolve())})
 print('Prepared',len(snapshots),'new files; no commit or push performed:',record)

def verify_local(repo,commit,p):
 raw=subprocess.check_output(['git','-C',str(repo),'ls-tree','-r','-l','-z',commit,'--',p['pdf'],p['dataset_path']]);seen={}
 for entry in raw.split(b'\0'):
  if not entry:continue
  meta,name=entry.split(b'\t');mode,kind,h,size=meta.split();name=name.decode();require(name in p['files'] and kind==b'blob','Unexpected blob');x=p['files'][name]
  require(h.decode()==x['git_blob_sha1'] and int(size)==x['bytes'] and blob(repo/name)==h.decode() and sha(repo/name)==x['sha256'],'Git filter, stale snapshot or blob mismatch: '+name);seen[name]=True
 require(set(seen)==set(p['files']),'Commit file set mismatch')

def commit(a):
 p=read(a.preflight);repo=Path(p['repo']);check_origin(repo,p['repository']);base=git(repo,'rev-parse','origin/'+p['branch']);require(not git(repo,'ls-tree',base,'--',p['pdf'],p['dataset_path']),'Destination now exists in base; stop')
 require(not Path(a.output).exists(),'Commit report exists; choose a new report for retry');secret_scan({name:repo/name for name in p['files']})
 for name,x in p['files'].items():require(sha(repo/name)==x['sha256'],'Prepared files changed')
 fd,index=tempfile.mkstemp(prefix='textbook-ocr-index-',dir=Path(a.output).resolve().parent);os.close(fd);Path(index).unlink();env=dict(os.environ,GIT_INDEX_FILE=index)
 try:
  git(repo,'read-tree',base,env=env);git(repo,'add','--',p['pdf'],p['dataset_path'],env=env)
  z=subprocess.check_output(['git','-C',str(repo),'diff','--cached','--name-status','-z',base],env=env).decode().split('\0')[:-1];pairs=list(zip(z[::2],z[1::2]));require(len(z)%2==0 and all(k=='A' for k,n in pairs) and {n for k,n in pairs}==set(p['files']),'Only exact new files may be committed')
  tree=git(repo,'write-tree','--missing-ok',env=env);c=git(repo,'commit-tree',tree,'-p',base,'-m',a.message,env=env);verify_local(repo,c,p)
  put(a.output,{'preflight':str(Path(a.preflight).resolve()),'base':base,'commit':c,'files_verified':len(p['files']),'only_additions':True,'all_git_blobs_match_local_bytes':True,'index_isolated':True});print(c)
 finally:
  if Path(index).exists():Path(index).unlink()

def push(a):
 require(a.publish_authorized,'Publish only when authorized by current user/session; pass --publish-authorized once authorization exists')
 r=read(a.commit_record);p=read(r['preflight']);repo=Path(p['repo']);check_origin(repo,p['repository']);verify_local(repo,r['commit'],p)
 require(not Path(a.output).exists(),'Push report exists');subprocess.run(['git','-C',str(repo),'-c','credential.helper=!gh auth git-credential','fetch','origin',p['branch']],check=True)
 require(git(repo,'rev-parse','origin/'+p['branch'])==r['base'],'Remote advanced. Stop; fetch, create new additive commit report from unchanged preflight on new base, inspect, then normal push. Never force.')
 subprocess.run(['git','-C',str(repo),'-c','credential.helper=!gh auth git-credential','push','origin',r['commit']+':refs/heads/'+p['branch']],check=True)
 put(a.output,{'commit':r['commit'],'repository':p['repository'],'branch':p['branch'],'push_returned_success':True,'remote_content_verification':'still required; do not claim fully delivered yet'})

def api(repository,path):return json.loads(subprocess.check_output(['gh','api','repos/'+repository+'/'+path]))

def verify_remote(a):
 repo=Path(a.repo).resolve();repository=validate_repository(a.repository);check_origin(repo,repository);safe_relative(a.pdf_path);safe_relative(a.dataset_path);require(re.fullmatch('[0-9a-f]{40}',a.commit) is not None,'Pin full commit SHA');require(not Path(a.output).exists(),'Existing verification is retained')
 expected={a.pdf_path:repo/a.pdf_path};expected.update({a.dataset_path+'/'+name:f for name,f in files(repo/a.dataset_path).items()});require(expected[a.pdf_path].is_file(),'Local expected PDF missing');remotecommit=api(repository,'git/commits/'+a.commit)
 def tree(h,recursive=False):
  x=api(repository,'git/trees/'+h+('?recursive=1' if recursive else ''));require(not x.get('truncated'),'Remote tree truncated; must enumerate subtrees, do not claim complete');return x['tree']
 root=tree(remotecommit['tree']['sha']);roots={x['path']:x for x in root};require(a.pdf_path in roots,'Root PDF missing');remote={a.pdf_path:roots[a.pdf_path]}
 parts=safe_relative(a.dataset_path).parts;current=root
 for part in parts:
  node=next((x for x in current if x['path']==part and x['type']=='tree'),None);require(node is not None,'Dataset tree missing');last=node;current=tree(node['sha'])
 remote.update({a.dataset_path+'/'+x['path']:x for x in tree(last['sha'],True) if x['type']=='blob'})
 require(set(remote)==set(expected),'Remote expected file names/count mismatch')
 for name,f in expected.items():require(remote[name]['size']==f.stat().st_size and remote[name]['sha']==blob(f),'Remote blob hash/size mismatch: '+name)
 report=read(a.pdf_report);require(sha(expected[a.pdf_path])==report['sha256'],'Expected PDF changed');h=hashlib.sha256();n=0
 url='https://raw.githubusercontent.com/'+repository+'/'+a.commit+'/'+urllib.parse.quote(a.pdf_path,safe='/')
 # Preserve the historically verified streaming method. Some gh wrappers cannot
 # transport binary responses (observed: transform: short source buffer).
 with urllib.request.urlopen(url,timeout=120) as response:
  for chunk in iter(lambda:response.read(1024*1024),b''):h.update(chunk);n+=len(chunk)
 require(n==report['bytes'] and h.hexdigest()==report['sha256'],'Downloaded PDF bytes/SHA256 mismatch')
 head=api(repository,'git/ref/heads/'+a.branch)['object']['sha'];comparison=api(repository,'compare/'+a.commit+'...'+head);require(comparison['status'] in ['identical','ahead'],'Published commit is not reachable from target branch')
 base='https://github.com/'+repository;result={'repository':repository,'commit':a.commit,'main_head':head,'commit_reachable_from_branch':True,'dataset_files_verified':len(expected)-1,'all_remote_git_blob_hashes_and_sizes_match':True,'pdf_downloaded_bytes':n,'pdf_download_sha256':h.hexdigest(),'pdf_download_sha256_match':True,'pdf_url':'https://raw.githubusercontent.com/'+repository+'/'+a.commit+'/'+urllib.parse.quote(a.pdf_path,safe='/'),'dataset_url':base+'/tree/'+a.commit+'/'+urllib.parse.quote(a.dataset_path,safe='/'),'commit_url':base+'/commit/'+a.commit,'release_created':False,'verification_note':'All delivered bytes matched local Git blob SHA1 and sizes; PDF additionally streamed from the actual public GitHub raw URL and SHA256 checked. Private-repository binary delivery is not validated by this entry. Does not assert semantic OCR accuracy.'};put(a.output,result);print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
 z=s.add_parser('prepare')
 for k in ['dataset','pdf','pdf-report','visual-report','repo','record-dir']:z.add_argument('--'+k,required=True)
 z.add_argument('--repository',default='yeyidi7570/01');z.add_argument('--branch',default='main');z.set_defaults(fn=prepare)
 z=s.add_parser('commit');z.add_argument('--preflight',required=True);z.add_argument('--output',required=True);z.add_argument('--message',required=True);z.set_defaults(fn=commit)
 z=s.add_parser('push');z.add_argument('--commit-record',required=True);z.add_argument('--output',required=True);z.add_argument('--publish-authorized',action='store_true');z.set_defaults(fn=push)
 z=s.add_parser('verify-remote')
 for k in ['repo','commit','pdf-path','dataset-path','pdf-report','output']:z.add_argument('--'+k,required=True)
 z.add_argument('--repository',default='yeyidi7570/01');z.add_argument('--branch',default='main');z.set_defaults(fn=verify_remote)
 a=p.parse_args();a.fn(a)
