from pathlib import Path
import json
p=Path('/workspace/workbook2019ru4_ocr_work');d=json.loads((p/'adjudication/decisions.completed.json').read_text());x=d['decisions']['R037:additions'];x['regions']=[z for z in x['regions'] if z['text']!='сладкий'];x['reason']='Primary further enlarged original packaging: Творог and 9% legible, stylized lower word not independently resolvable. Remove unsupported сладкий proposal; retain original graphic and uncertainty. Raw and both independent rounds unchanged.'
d['unresolved_by_page']['37']=[{'bbox':[265,345,380,418],'reason':'Original packaging stylized lower small word not reliably readable. Do not infer it from task prose. Original image retained; only Творог and 9% transcribed.'}]
(p/'adjudication/decisions.refined.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
