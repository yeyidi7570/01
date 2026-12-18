from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw
p=Path('/workspace/speech2018_ocr_work');a=Path('/workspace/speech2018_render_v3');b=Path('/workspace/speech2018_render_v4');assert (b/'pdf_validation.json').exists()
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();changed=[n for n in range(1,85) if h(a/'rendered'/f'{n:03}.png')!=h(b/'rendered'/f'{n:03}.png')];print('Changed rendered pages:',changed)
record={'previous_source_and_final_visual_review':'All84originalscans and all21v3contacts directly viewed.','pixel_identical_to_reviewed_v3':[n for n in range(1,85) if n not in changed],'changed_pages_requiring_final_direct_view':changed};(p/'review/render_revision_comparison.json').write_text(json.dumps(record,indent=2)+'\n')
for k in range(0,len(changed),4):
 sheet=Image.new('RGB',(1040,1500),'#ddd');d=ImageDraw.Draw(sheet)
 for j,n in enumerate(changed[k:k+4]):
  im=Image.open(b/'rendered'/f'{n:03}.png');im.thumbnail((510,710));x=(j%2)*520;y=(j//2)*750;sheet.paste(im,(x,y+25));d.text((x+5,y+5),f'FINAL V4 PDF {n}',fill='black')
 sheet.save(p/'inspection'/f'v4_modified_{k//4}.jpg')
