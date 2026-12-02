"""Repeat the three-page retained-data validation in a NEW output directory.
No OCR unless --run-inference is supplied. Never mutates a source dataset.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image
import jsonschema
from ocr import read, sha, put, validate_page, bbox_ok


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dataset',required=True);p.add_argument('--output',required=True)
    p.add_argument('--pages',default='6,18,119')
    p.add_argument('--run-inference',action='store_true')
    p.add_argument('--paddle-python',default='/workspace/ocr_work/venv/bin/python')
    p.add_argument('--cache',default='/workspace/ocr_work/cache')
    a=p.parse_args();root=Path(a.output).resolve()
    if root.exists():raise FileExistsError('Validation output must be NEW')
    tool=Path(__file__).with_name('ocr.py');review=tool.with_name('review.py')
    repo=Path(__file__).resolve().parents[4]
    ds=Path(a.dataset).resolve();events=[]
    def run(args,success=True):
        cmd=[sys.executable,str(tool),*map(str,args)]
        r=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        events.append(dict(command=cmd,returncode=r.returncode,output=r.stdout))
        if (r.returncode==0)!=success:raise AssertionError(r.stdout)
        return r
    work=root/'replay'
    run(['replay','--dataset',ds,'--pages',a.pages,'--output',work])
    run(['check','--work',work,'--require-final','--report',root/'check.json'])
    # Reuse must not change any retained per-page bytes.
    before={str(f.relative_to(work)):sha(f) for f in work.rglob('*') if f.is_file()}
    run(['replay','--dataset',ds,'--pages',a.pages,'--output',work])
    assert before=={str(f.relative_to(work)):sha(f) for f in work.rglob('*') if f.is_file()}
    wiki=read(work/'review/reused_wiki.json')
    jsonschema.validate(wiki,read(repo/'wiki-data/wiki.schema.json'))
    q=read(work/'source_profile.json')
    # Actual 2026 rendering recipe only. Other books select their recorded recipe.
    prepared=root/'prepared'
    run(['prepare','--pdf',q['source_pdf_path'],'--book',q['book'],'--book-id',q['book_id'],
         '--language',q['language'],'--pages',a.pages,'--scale','2','--output',prepared])
    pixel_checks=[]
    for pg in read(work/'pages_profile.json'):
        n=pg['pdf_page_number'];f=f'{n:03}.png'
        src=Image.open(work/'original'/f);new=Image.open(prepared/'original'/f)
        assert src.size==new.size and src.tobytes()==new.tobytes()
        raw=read(work/'raw'/f'{n:03}.json');final=read(work/'final'/f'{n:03}.json')
        ids=validate_page(raw,n,*src.size);fids=validate_page(final,n,*src.size)
        assert ids<=fids
        pixel_checks.append(dict(pdf_page=n,size=list(src.size),pixels_identical=True,
            original_png_sha256=sha(work/'original'/f),raw_lines=len(raw['lines']),
            final_line_records=len(final['lines']),active_final_lines=sum(bool(l['text']) for l in final['lines'])))
    run(['export','--work',work,'--output',root/'export'])
    exported=root/'export'/(q['book']+'_数据')
    run(['export','--work',work,'--output',root/'export'],success=False)
    run(['handoff','--dataset',exported,'--output',root/'handoff'])
    scanmap=read(root/'handoff/scans.json');page_refs=read(root/'handoff/pages.json')
    assert len(scanmap)==len(pixel_checks)==len(page_refs)
    for page in page_refs:
        assert {'id','pdf_page','printed_page','width','height','scan_asset_id','scan_path'}<=set(page)
        f=Path(scanmap[page['scan_asset_id']]);assert f.is_file() and sha(f)==page['scan_sha256']
        assert Image.open(f).size==(page['width'],page['height'])
    # No silent config change; original selected-scope profile remains immutable.
    run(['prepare','--pdf',q['source_pdf_path'],'--book',q['book'],'--book-id',q['book_id'],
         '--language',q['language'],'--pages',a.pages,'--size','992x1418','--output',prepared],success=False)
    sample=read(work/'raw'/f'{pixel_checks[0]["pdf_page"]:03}.json')
    import copy
    bad=copy.deepcopy(sample);bad['lines'][0]['bbox']=[-1,0,2,2]
    try:validate_page(bad,sample['page'],sample['width'],sample['height'])
    except ValueError:pass
    else:raise AssertionError('Out-of-bounds box accepted')
    bad=copy.deepcopy(sample);bad['lines'].append(bad['lines'][0])
    try:validate_page(bad,sample['page'],sample['width'],sample['height'])
    except ValueError:pass
    else:raise AssertionError('Duplicate ID accepted')
    subprocess.run([sys.executable,str(review),'compare','--work',str(work),'--output',str(root/'compare')],check=True)
    r=subprocess.run([sys.executable,str(review),'assemble','--work',str(work),
        '--decisions',str(root/'compare/decisions.template.json'),'--output',str(root/'invalid_final')],capture_output=True,text=True)
    assert r.returncode!=0 and not (root/'invalid_final').exists()
    inference=None
    if a.run_inference:
        n=pixel_checks[0]['pdf_page']
        flags=['infer','--work',prepared,'--pages',n,'--kind','both','--python',a.paddle_python,
               '--cache',a.cache,'--det-limit','1800','--timeout','180','--retries','1']
        r=run(flags);inference=json.loads(r.stdout)
        r=run(flags);assert all(x['status']=='reused_valid' and x['attempts']==0 for x in json.loads(r.stdout)['page_results'])
        # Force a real timeout on one missing page. No successful artifact may appear.
        n2=pixel_checks[1]['pdf_page']
        run(['infer','--work',prepared,'--pages',n2,'--kind','raw','--python',a.paddle_python,
             '--cache',a.cache,'--det-limit','1800','--timeout','0.001','--retries','1'],success=False)
        assert not (prepared/'raw'/f'{n2:03}.json').exists()
    result=dict(validation_mode='retained three-page replay + optional isolated live inference',
        source_dataset=str(ds),source_pdf_sha256=q['sha256'],pages=pixel_checks,
        checks=dict(existing_wiki_schema=True,all_five_retained_artifact_types=True,
            full_source_png_pixels_identical=True,stable_raw_ids=True,source_and_image_hashes=True,
            duplicate_ids_rejected=True,out_of_bounds_rejected=True,export_overwrite_blocked=True,
            render_config_overwrite_blocked=True,identical_replay_unchanged=True,
            unfilled_adjudication_blocked=True,downstream_scan_and_page_contract=True),
        live_inference=inference,commands=events,
        limits=['Not a fresh three-page proofreading pass; original final data reused unchanged.',
            'No human/teacher confirmation asserted. Source images directly inspected by root Agent separately.',
            'Structural success cannot prove absence of missed text or correct 2D mathematics.',
            'Temporary handoff is not a complete segmentation lesson and creates no modules.'])
    put(root/'results.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='commands'},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
