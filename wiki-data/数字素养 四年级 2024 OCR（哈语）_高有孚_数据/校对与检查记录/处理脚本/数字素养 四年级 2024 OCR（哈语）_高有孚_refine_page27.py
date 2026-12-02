from pathlib import Path
import inspect,shutil
import render_book as r
P=r.P
before=P/'rebuilt_before_palette_repair';before.mkdir(exist_ok=True)
for ext in ['pdf','json']:shutil.copy2(P/'rebuilt_pages'/f'027.{ext}',before/f'027.{ext}')
code=('def paint_background'+Path('/workspace/math2023p2_work/rebuild.py').read_text().split('def paint_background',1)[1].split('\ndef ',1)[0]).replace('colors=48,method=Image.Quantize.FASTOCTREE','colors=64,method=Image.Quantize.MEDIANCUT').replace('colors[:48]','colors[:64]').replace('width=.50','width=1.8').replace('width=.38','width=.8')
exec(code,r.geo.__dict__)
r.build(27,'final')
