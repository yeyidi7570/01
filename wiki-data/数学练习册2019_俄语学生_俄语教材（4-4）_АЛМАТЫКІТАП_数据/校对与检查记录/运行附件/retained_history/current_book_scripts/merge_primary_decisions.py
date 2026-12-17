from pathlib import Path
import json
p=Path('/workspace/workbook2019ru4_ocr_work');r=p/'adjudication';full=json.loads((r/'differences.json').read_text());bykey={z['key']:z for z in full['items']};out={}
for a,b in [(1,15),(16,29),(30,43),(44,57),(58,71),(72,85)]:
 part=p/f'adjudication_{a:03}_{b:03}';d=json.loads((part/'differences.json').read_text());choices=json.loads((part/'primary_decisions.json').read_text())
 for z in d['items']:assert bykey[z['key']]==z,'Independent review changed after primary inspection'
 assert set(choices)=={z['key'] for z in d['items']};assert not set(out)&set(choices);out.update(choices)
assert set(out)==set(bykey)
x=json.loads((r/'decisions.template.json').read_text());x.update(reviewer_type='AI',reviewer='Codex primary source-scan reviewer',visual_review_pages=list(range(1,86)),decisions=out,notes=['All85 full originals inspected via22 contact sheets, disputed lines and fine details directly enlarged. Two independent AI rounds, not human confirmation.','PDF82–84 are original blank grid exercise pages and retained.','Primary rejected incorrect 1 РУБЛЬ coin reading on PDF23: source coin is 1 копейка; no serial numbers invented.'])
(r/'decisions.completed.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n');print(len(out),'source-adjudicated decisions merged; unchanged inputs verified')
