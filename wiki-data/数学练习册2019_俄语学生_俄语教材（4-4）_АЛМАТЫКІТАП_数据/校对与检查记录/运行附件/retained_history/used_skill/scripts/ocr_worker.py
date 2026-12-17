"""One isolated page. Configuration extracted from math2026p1_work/run_ocr.py.
Run with the Paddle venv; deliberately does not import PyMuPDF/jsonschema.
"""
import argparse
import json
import os
from pathlib import Path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--image', required=True)
    p.add_argument('--page', type=int, required=True)
    p.add_argument('--output', required=True)
    p.add_argument('--kind', choices=['raw', 'layout'], required=True)
    p.add_argument('--cache', required=True)
    p.add_argument('--language', choices=['kk-Cyrl', 'ru-Cyrl'], required=True)
    p.add_argument('--det-limit', type=int, choices=[1600, 1800], required=True)
    a = p.parse_args()
    os.environ.update(PADDLE_PDX_CACHE_HOME=a.cache,
                      PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK='True',
                      XDG_CACHE_HOME=a.cache, HF_HOME=str(Path(a.cache) / 'hf'),
                      OMP_NUM_THREADS='2')
    from PIL import Image
    from importlib.metadata import version
    models = Path(a.cache) / 'official_models'
    required = ['PP-OCRv5_mobile_det', 'cyrillic_PP-OCRv5_mobile_rec'] if a.kind == 'raw' else ['PP-DocLayout-S']
    for name in required:
        if not (models / name / 'inference.yml').is_file():
            raise FileNotFoundError(f'Official cached model missing: {models / name}; see references/models.md')
    if a.kind == 'raw':
        from paddleocr import PaddleOCR
        model = PaddleOCR(
            text_detection_model_name=required[0], text_recognition_model_name=required[1],
            text_detection_model_dir=str(models / required[0]),
            text_recognition_model_dir=str(models / required[1]),
            use_doc_orientation_classify=False, use_doc_unwarping=False,
            use_textline_orientation=False, device='cpu', cpu_threads=2,
            enable_mkldnn=True, text_det_limit_side_len=a.det_limit,
            text_det_limit_type='max', text_recognition_batch_size=16,
            text_rec_score_thresh=0.0)
    else:
        from paddleocr import LayoutDetection
        model = LayoutDetection(model_name=required[0], model_dir=str(models / required[0]),
                                device='cpu', cpu_threads=1, enable_mkldnn=True)
    result = list(model.predict(a.image))[0].json
    if isinstance(result, str):
        result = json.loads(result)
    if a.kind == 'raw':
        r = result.get('res', result)
        assert len(r['rec_texts']) == len(r['rec_polys']) == len(r['rec_scores'])
        lines = []
        for i, (s, poly, score) in enumerate(zip(r['rec_texts'], r['rec_polys'], r['rec_scores'])):
            xs, ys = zip(*poly)
            lines.append(dict(id=str(i), text=s, bbox=[min(xs), min(ys), max(xs), max(ys)],
                              poly=poly, score=score))
        lines.sort(key=lambda z: (round(z['bbox'][1] / 7), z['bbox'][0]))
        w, h = Image.open(a.image).size
        result = dict(page=a.page, pdf_page_number=a.page, width=w, height=h, lines=lines,
                      provenance=dict(engine='PP-OCRv5', detection=required[0],
                                      recognition=required[1], language=a.language,
                                      paddleocr_version=version('paddleocr'),
                                      paddlepaddle_version=version('paddlepaddle')))
    # Parent chooses a unique attempt path; successful attempt is atomically promoted.
    Path(a.output).write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
