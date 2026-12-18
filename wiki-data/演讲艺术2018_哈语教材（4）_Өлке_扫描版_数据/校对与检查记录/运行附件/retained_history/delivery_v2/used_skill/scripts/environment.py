"""Record actual interpreter/package/model identities without importing Paddle."""
import argparse
import json
import platform
import subprocess
import sys
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
from ocr import sha, put


def packages():
    out={}
    for p in ['PyMuPDF','Pillow','jsonschema','paddleocr','paddlex','paddlepaddle',
              'numpy','opencv-python','opencv-contrib-python']:
        try:out[p]=version(p)
        except PackageNotFoundError:out[p]=None
    return dict(executable=sys.executable,python=platform.python_version(),packages=out)


def collect(worker,cache):
    r=subprocess.run([worker,str(Path(__file__).resolve()),'--packages-only'],
                     capture_output=True,text=True,check=True,timeout=30)
    models=[]
    for name in ['PP-OCRv5_mobile_det','cyrillic_PP-OCRv5_mobile_rec','PP-DocLayout-S']:
        d=Path(cache)/'official_models'/name
        files=[dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p))
               for p in sorted(d.glob('*')) if p.is_file()]
        models.append(dict(name=name,path=str(d.resolve()),exists=d.is_dir(),files=files))
    return dict(main=packages(),paddle_worker=json.loads(r.stdout),model_cache=models)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--packages-only',action='store_true')
    p.add_argument('--python');p.add_argument('--cache');p.add_argument('--output')
    a=p.parse_args()
    if a.packages_only:print(json.dumps(packages()))
    else:
        if not all([a.python,a.cache,a.output]):p.error('--python --cache --output are required')
        put(a.output,collect(a.python,a.cache))
