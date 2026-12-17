from pathlib import Path
from PIL import Image,ImageDraw
p=Path('/workspace/workbook2019ru4_ocr_work');(p/'inspection').mkdir(exist_ok=True)
for a in range(1,86,4):
 nums=list(range(a,min(a+4,86)));out=p/'inspection'/f'source_{a:03}.jpg'
 if out.exists():continue
 if not all((p/'original'/f'{n:03}.png').exists() for n in nums):break
 sheet=Image.new('RGB',(1120,1530),'#ddd');d=ImageDraw.Draw(sheet)
 for k,n in enumerate(nums):
  im=Image.open(p/'original'/f'{n:03}.png');im.thumbnail((540,735));x=k%2*560;y=k//2*765;d.text((x+3,y+2),f'PDF {n}',fill='black');sheet.paste(im,(x,y+22))
 sheet.save(out,quality=90)
print('contact count',len(list((p/'inspection').glob('source_*.jpg'))))
