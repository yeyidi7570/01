"""Read-only catalog/PDF/page/model-script inventory; writes only a new report."""
import argparse
import collections
import subprocess
from pathlib import Path
import fitz
from PIL import Image
from ocr import read, put, sha, TAGS


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',default='.');p.add_argument('--workspace',default='/workspace')
    p.add_argument('--output',required=True);a=p.parse_args()
    repo=Path(a.repo).resolve();data=repo/'wiki-data';out=[]
    for entry in read(data/'catalog.json')['books']:
        f=data/entry['wiki_json'];w=read(f);base=f.parent;b=entry['original_basename']
        source=(base/w['source_pdf']['path']).resolve()
        with fitz.open(source) as doc:
            sizes=collections.Counter(f'{p.rect.width:.3f}x{p.rect.height:.3f},r{p.rotation}' for p in doc)
            count=len(doc)
        images=collections.Counter();missing=[]
        for page in w['pages']:
            im=base/page['image']
            if im.exists():images['x'.join(map(str,Image.open(im).size))]+=1
            else:missing.append(str(im))
        counts={tag:len(read(base/f'{b}_{tag}.json')['pages']) for tag in TAGS.values()}
        scripts=[dict(path=str(s.relative_to(repo)),sha256=sha(s))
                 for s in sorted((base/'校对与检查记录').rglob('*.py'))]
        out.append(dict(book_id=entry['book_id'],filename=entry['source_filename'],
            source_pdf=str(source.relative_to(repo)),source_sha256_recorded=w['source_pdf']['sha256'],
            pdf_actual_pages=count,pdf_sizes=dict(sizes),wiki_json=str(f.relative_to(repo)),
            wiki_pages=len(w['pages']),full_page_images_present=sum(images.values()),
            image_sizes=dict(images),missing_images=missing,data_counts=counts,archived_scripts=scripts,
            provenance=w.get('provenance')))
    workspaces=[]
    for d in sorted(Path(a.workspace).glob('*work')):
        workspaces.append(dict(path=str(d),scripts=[dict(path=str(s),sha256=sha(s)) for s in sorted(d.glob('*.py'))],
            reports_and_logs=[str(s) for s in sorted(d.rglob('*')) if s.is_file() and
                              s.suffix in ['.json','.log'] and ('review' in str(s) or s.parent==d)]))
    head=subprocess.run(['git','rev-parse','HEAD'],cwd=repo,capture_output=True,text=True,check=True).stdout.strip()
    put(a.output,dict(repo_head=head,books=out,workspaces=workspaces,
        totals=dict(books=len(out),pdf_pages=sum(x['pdf_actual_pages'] for x in out),
                    full_page_images=sum(x['full_page_images_present'] for x in out))))


if __name__=='__main__':main()
