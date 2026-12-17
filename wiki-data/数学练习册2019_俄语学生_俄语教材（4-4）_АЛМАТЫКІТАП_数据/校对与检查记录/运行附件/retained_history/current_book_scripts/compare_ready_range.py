from pathlib import Path
import sys,json
sys.path.insert(0,'/workspace/ocr_restore/used_skill/scripts')
import review
p=Path('/workspace/workbook2019ru4_ocr_work');a,b=map(int,sys.argv[1:3]);selected=list(range(a,b+1));review.scope=lambda _:selected
out=p/f'adjudication_{a:03}_{b:03}';out.mkdir(exist_ok=False)
items=review.differences(p);(out/'differences.json').write_text(json.dumps({'scope':selected,'status':'partial comparison only; full-input fingerprint required for final assembly','items':items},ensure_ascii=False,indent=2)+'\n');print(len(items),'partial comparison objects',out)
