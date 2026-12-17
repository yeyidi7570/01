"""Fault injection into NEW disposable copies only; never edit a retained work."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from ocr import read, put, sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',required=True);p.add_argument('--output',required=True)
    p.add_argument('--python',required=True);p.add_argument('--cache',required=True)
    a=p.parse_args();source=Path(a.work).resolve();root=Path(a.output).resolve()
    if root.exists():raise FileExistsError('Safety-test root must be NEW')
    original={str(f.relative_to(source)):sha(f) for f in source.rglob('*') if f.is_file()}
    root.mkdir(parents=True);tool=Path(__file__).with_name('ocr.py');events=[]
    def fixture(name):
        d=root/name;d.mkdir()
        for tag in ['original','raw','layout','round1','round2','final']:
            shutil.copytree(source/tag,d/tag)
        (d/'review').mkdir()
        for fn in ['source_profile.json','pages_profile.json']:shutil.copy2(source/fn,d/fn)
        return d
    def check(d,success):
        r=subprocess.run([sys.executable,str(tool),'check','--work',str(d),'--require-final'],capture_output=True,text=True)
        assert (r.returncode==0)==success,r.stdout+r.stderr
        events.append(dict(test=d.name,returncode=r.returncode,output=r.stdout+r.stderr))
        return r
    n=read(source/'source_profile.json')['processed_pdf_pages'][0];fn=f'{n:03}.json'
    d=fixture('missing_image');(d/'original'/f'{n:03}.png').unlink();check(d,False)
    d=fixture('bad_review_id');r=read(d/'round2'/fn);r['corrections']['NO_SUCH_RAW_ID']='test fixture'
    (d/'round2'/fn).write_text(__import__('json').dumps(r));check(d,False)
    d=fixture('unresolved_final');r=read(d/'final'/fn);r.setdefault('uncertainties',[]).append('SAFETY_TEST_PENDING_SENTINEL')
    (d/'final'/fn).write_text(__import__('json').dumps(r));result=read_result=check(d,True)
    assert 'SAFETY_TEST_PENDING_SENTINEL' in result.stdout
    d=fixture('invalid_raw_immutable');f=d/'raw'/fn;f.write_text('{broken JSON');before=sha(f)
    r=subprocess.run([sys.executable,str(tool),'infer','--work',str(d),'--pages',str(n),'--kind','raw',
        '--python',a.python,'--cache',a.cache,'--det-limit','1800'],capture_output=True,text=True)
    assert r.returncode!=0 and sha(f)==before
    events.append(dict(test=d.name,returncode=r.returncode,output=r.stdout+r.stderr,invalid_existing_bytes_unchanged=True))
    assert original=={str(f.relative_to(source)):sha(f) for f in source.rglob('*') if f.is_file()}
    put(root/'results.json',dict(tests=events,source_work_unchanged=True,
        note='All faults injected in separate disposable copies, not original source/retained outputs.'))
    print('4 fault-injection tests passed; retained source work unchanged')


if __name__=='__main__':main()
