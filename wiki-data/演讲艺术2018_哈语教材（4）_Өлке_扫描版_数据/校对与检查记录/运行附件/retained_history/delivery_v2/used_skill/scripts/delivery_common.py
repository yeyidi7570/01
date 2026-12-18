"""Small delivery helpers; preserve original OCR formats and immutable outputs."""
import hashlib,json,re,os
from pathlib import Path,PurePosixPath

def require(ok,message):
 if not ok:raise ValueError(message)
def read(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def canonical(o):return hashlib.sha256(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def put(p,o):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('x') as f:f.write(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def scoped(work,pages=None):
 values=read(Path(work)/'source_profile.json')['processed_pdf_pages']
 if pages is None or pages=='all':return values
 out=set()
 for token in pages.split(','):
  if '-' in token:
   a,b=map(int,token.split('-'));out.update(range(a,b+1))
  else:out.add(int(token))
 require(out and out<=set(values),'Pages outside confirmed processed range')
 return sorted(out)
def safe_relative(s):
 p=PurePosixPath(s)
 require(not p.is_absolute() and p.parts and all(x not in ['..','.git'] for x in p.parts),'Unsafe relative path')
 return p

def files(root):
 root=Path(root);out={}
 for p in sorted(root.rglob('*')):
  require(not p.is_symlink(),'Symlink in delivered dataset: '+str(p))
  if p.is_file():out[p.relative_to(root).as_posix()]=p
 return out

def secret_scan(paths):
 patterns=[rb'gh[pousr]_[A-Za-z0-9]{25,}',rb'github_pat_[A-Za-z0-9_]{25,}',rb'AKIA[0-9A-Z]{16}',rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',rb'sk-(?:proj-)?[A-Za-z0-9_-]{30,}',rb'AIza[0-9A-Za-z_-]{30,}']
 flagged=[]
 for name,p in paths.items():
  if p.suffix.lower() in ['.json','.jsonl','.py','.log','.md','.txt','.yaml','.yml','.html','.sh','.env','.toml','.ini','.cfg'] or p.name.startswith('.env'):
   data=p.read_bytes()
   if any(re.search(q,data) for q in patterns) or re.search(rb'(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*[=:]\s*[\x22\x27]?[A-Za-z0-9_+/.-]{24,}',data):flagged.append(name)
 require(not flagged,'Possible sensitive information; STOP, inspect privately; paths only: '+repr(flagged))
 return 'Known credential-pattern checks passed; not a guarantee of absence of every possible secret.'
