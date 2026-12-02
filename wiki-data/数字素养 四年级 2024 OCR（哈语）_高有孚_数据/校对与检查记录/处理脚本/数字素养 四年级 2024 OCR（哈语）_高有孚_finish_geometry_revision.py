from pathlib import Path
import shutil,subprocess
P=Path('/workspace/digital_literacy_work');out=Path('/workspace/output/数字素养 四年级 2024 OCR（哈语）_高有孚_OCR.pdf');shutil.move(out,P/'rebuilt_before_geometry_repair'/'merged.pdf')
for script,log in [('finish_pdf.py','finish_geometry_revision.log'),('export_data.py','export_data_geometry_revision.log')]:
 with open(P/'review'/log,'w') as f:subprocess.run(['python',str(P/script)],stdout=f,stderr=subprocess.STDOUT,check=True)
print('complete')
