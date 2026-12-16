import os
os.environ.update(PADDLE_PDX_CACHE_HOME='/workspace/workbook2019_model_cache',PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK='True',OMP_NUM_THREADS='2')
from paddleocr import PaddleOCR,LayoutDetection
m=PaddleOCR(text_detection_model_name='PP-OCRv5_mobile_det',text_recognition_model_name='cyrillic_PP-OCRv5_mobile_rec',use_doc_orientation_classify=False,use_doc_unwarping=False,use_textline_orientation=False,device='cpu',cpu_threads=2,enable_mkldnn=True,text_det_limit_side_len=1800,text_det_limit_type='max',text_recognition_batch_size=16,text_rec_score_thresh=0.0)
n=LayoutDetection(model_name='PP-DocLayout-S',device='cpu',cpu_threads=1,enable_mkldnn=True)
print('OFFICIAL_MODELS_READY',flush=True)
