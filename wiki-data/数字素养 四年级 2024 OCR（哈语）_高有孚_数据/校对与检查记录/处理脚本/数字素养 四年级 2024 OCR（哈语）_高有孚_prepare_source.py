"""Reproduce source rasterization at its actual embedded 1800-pixel width, without upsampling."""
import importlib.util,argparse
from pathlib import Path
P=Path('/workspace/digital_literacy_work');B='数字素养 四年级 2024 OCR（哈语）_高有孚'
spec=importlib.util.spec_from_file_location('ocr','/workspace/github-delivery-01/.agents/skills/textbook-ocr/scripts/ocr.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.prepare(argparse.Namespace(pdf=str(P/'source'/(B+'.pdf')),book=B,book_id='digital-literacy-2024-kk-grade4-gaoyoufu',output=str(P),pages='all',language='kk-Cyrl',scale=1.0,size=None,source_uri='https://drive.google.com/file/d/1P0muWsKsWwINQvCTAizmsIQoCdSUBJkM/view',retain_native=True))
