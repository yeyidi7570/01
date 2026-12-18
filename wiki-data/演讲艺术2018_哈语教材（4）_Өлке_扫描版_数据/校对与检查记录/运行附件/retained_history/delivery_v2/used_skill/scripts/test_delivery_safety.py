"""Run local-only publication safety tests against an exported replay dataset.
Creates a throwaway Git repository, no fetch/push and no changes to real repositories.
"""
import argparse,copy,json,shutil,subprocess,sys
from pathlib import Path
import publish_github as pub
from delivery_common import *
def main(a):
 out=Path(a.output).resolve();require(not out.exists(),'Keep previous test run');out.mkdir(parents=True);repo=out/'repo';repo.mkdir();results=[]
 def run(*args):return subprocess.check_output(list(args),stderr=subprocess.STDOUT).decode().strip()
 def g(*args):return run('git','-C',str(repo),*args)
 def rejected(name,fn):
  try:fn()
  except (ValueError,FileExistsError) as e:results.append({'test':name,'passed':True,'rejection':str(e)[:260]})
  else:raise AssertionError('Expected fail-closed: '+name)
 g('init','-b','main');g('config','user.name','Local fixture');g('config','user.email','fixture@example.invalid');(repo/'existing.txt').write_text('Existing project data must remain unchanged.\n');g('add','existing.txt');g('commit','-m','Fixture baseline');base=g('rev-parse','HEAD');g('remote','add','origin','https://github.com/fixture/test.git');g('update-ref','refs/remotes/origin/main',base)
 g('read-tree','--empty') # Simulate no-checkout index with apparent deletion of baseline files.
 (repo/'unrelated.txt').write_text('Already staged by another task.\n');g('add','unrelated.txt');index_before=(repo/'.git/index').read_bytes();ds=Path(a.dataset).resolve();r=read(a.pdf_report);v=read(a.visual_report);pdf=Path(r['pdf_path']);book=ds.name[:-3]
 pub.prepare(argparse.Namespace(repo=str(repo),repository='fixture/test',branch='main',dataset=str(ds),pdf=str(pdf),pdf_report=a.pdf_report,visual_report=a.visual_report,record_dir=str(out/'records')))
 pre=out/'records/preflight.json';commit_record=out/'records/commit.json';pub.commit(argparse.Namespace(preflight=str(pre),output=str(commit_record),message='Local delivery fixture only'))
 c=read(commit_record)['commit'];require(g('rev-parse','HEAD')==base and (repo/'.git/index').read_bytes()==index_before,'Default HEAD/index changed');require(g('show',c+':existing.txt')=='Existing project data must remain unchanged.','Existing blob modified');results.append({'test':'additive_commit_preserves_default_index_HEAD_and_existing_blob','passed':True,'files_verified':read(commit_record)['files_verified']})
 rejected('second_prepare_does_not_overwrite_local_files',lambda:pub.prepare(argparse.Namespace(repo=str(repo),repository='fixture/test',branch='main',dataset=str(ds),pdf=str(pdf),pdf_report=a.pdf_report,visual_report=a.visual_report,record_dir=str(out/'records_again'))))
 g('update-ref','refs/remotes/origin/main',c);rejected('destination_already_in_remote_base_rejected',lambda:pub.commit(argparse.Namespace(preflight=str(pre),output=str(out/'records/second_commit.json'),message='Must fail')));g('update-ref','refs/remotes/origin/main',base)
 rejected('wrong_origin_rejected',lambda:pub.check_origin(repo,'another/repository'))
 vv=copy.deepcopy(v);vv['pdf_sha256']='0'*64;rejected('stale_visual_report_rejected',lambda:pub.dataset_check(ds,pdf,r,vv))
 rr=copy.deepcopy(r);rr['final_page_object_sha256'][str(r['processed_pdf_pages'][0])]='0'*64;rejected('mismatched_final_revision_rejected',lambda:pub.dataset_check(ds,pdf,rr,v))
 mutated=repo/pdf.name;mutated.write_bytes(mutated.read_bytes()+b'fixture mutation');rejected('modified_prepared_pdf_rejected',lambda:pub.verify_local(repo,c,read(pre)))
 tokenfile=out/'synthetic_secret.txt';tokenfile.write_text('ghp_'+'A'*36);rejected('credential_candidate_stops_with_path_only',lambda:secret_scan({'synthetic_secret.txt':tokenfile}))
 require('ghp_' not in results[-1]['rejection'],'Credential value leaked in diagnostic')
 rejected('push_without_session_authorization_stops_before_network',lambda:pub.push(argparse.Namespace(publish_authorized=False,commit_record=str(commit_record),output=str(out/'records/no_push.json'))))
 copied=out/'damaged'/ds.name;shutil.copytree(ds,copied);next((copied/'来源/页面').glob('*.png')).unlink();rejected('missing_source_image_detected',lambda:pub.dataset_check(copied,pdf,r,v))
 put(out/'results.json',{'tests':results,'all_passed':all(x['passed'] for x in results),'network_calls':0,'real_repository_modified':False,'new_remote_commits':0,'note':'Local fixtures test fail-closed safeguards; historical real push evidence is separate.'});print(json.dumps({'tests_passed':len(results),'network_calls':0,'real_repository_modified':False}))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ['dataset','pdf-report','visual-report','output']:p.add_argument('--'+k,required=True)
 main(p.parse_args())
