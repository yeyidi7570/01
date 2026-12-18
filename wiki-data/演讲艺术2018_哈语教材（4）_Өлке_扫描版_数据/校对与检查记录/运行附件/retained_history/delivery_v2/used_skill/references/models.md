# 模型、环境与可运行入口

## 实测环境（2026-11-30，不冒充历史锁文件）

|用途|当前解释器|实测依赖|
|---|---|---|
|PDF/编排/检查|`python`|Python3.11+；PyMuPDF1.26.6、Pillow13.0.0、jsonschema4.26.0|
|识别/版面|`/workspace/ocr_work/venv/bin/python`|paddleocr3.7.0、paddlex3.7.2、paddlepaddle3.2.2、numpy2.3.5、Pillow13.0.0|

两环境不同：Paddle venv 未安装 PyMuPDF/jsonschema，不用它运行主编排；主 Python 不因此被认为安装了Paddle。精确 Python、OpenCV 包名、模型文件SHA和来源脚本校验见 `../validation/environment.json`。以上是检查时环境，不代表17本历史均用同一依赖版本。CPU可用，本流程不要求GPU。

复用当前 venv/cache，避免无必要重装。如果新机器缺失，可分别建编排与推理venv，通过PyPI官方包发布安装上述实测版本，例如：

```sh
python -m venv /workspace/ocr-main-venv
/workspace/ocr-main-venv/bin/python -m pip install PyMuPDF==1.26.6 Pillow==13.0.0 jsonschema==4.26.0
python -m venv /workspace/ocr-paddle-venv
/workspace/ocr-paddle-venv/bin/python -m pip install paddlepaddle==3.2.2 paddleocr==3.7.0 paddlex==3.7.2 numpy==2.3.5 Pillow==13.0.0
```

这条全新安装命令本次未在空机器重装验证；系统架构/镜像如没有对应wheel，按官方安装说明处理并记录差异，不能假称复现成功。以当前现成环境的实际推理验证为证据。

## 已实际采用的模型

- 检测 `PP-OCRv5_mobile_det`。
- 西里尔识别 `cyrillic_PP-OCRv5_mobile_rec`，哈萨克语和俄语书均采用；不是汉字/英文默认模型。
- 版面 `PP-DocLayout-S`，提供 `label,score,coordinate` 等候选，不是已确认表格或公式结构。
- 当前缓存 `/workspace/ocr_work/cache/official_models/<模型名>/`，检查 `inference.yml`、`inference.json`、`inference.pdiparams`。新worker显式指向这三个目录，不依赖默认模型名称。安装版PaddleOCR的默认版本可能转为v6，**不得省略v5模型名让其静默替换**。

官方资料：
[PaddleOCR仓库](https://github.com/PaddlePaddle/PaddleOCR)、
[PaddleOCR文档](https://www.paddleocr.ai/)、
[PaddleX仓库](https://github.com/PaddlePaddle/PaddleX)、
[PaddlePaddle安装](https://www.paddlepaddle.org.cn/install/quick)。
只从官方SDK的命名模型下载机制或上述官方文档列出的权重地址取得缺失模型，不拼第三方下载URL。

缓存缺失时，先用指定Paddle解释器运行以下官方API初始化（**仅缺失时**；初始化会下载官方命名权重，不是OCR全书）：

```sh
PADDLE_PDX_CACHE_HOME=/workspace/ocr_work/cache \
PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True \
/workspace/ocr_work/venv/bin/python - <<'PY'
from paddleocr import PaddleOCR, LayoutDetection
ocr = PaddleOCR(text_detection_model_name='PP-OCRv5_mobile_det',
    text_recognition_model_name='cyrillic_PP-OCRv5_mobile_rec',
    use_doc_orientation_classify=False, use_doc_unwarping=False,
    use_textline_orientation=False, device='cpu',cpu_threads=2,enable_mkldnn=True,
    text_det_limit_side_len=1800,text_det_limit_type='max',
    text_recognition_batch_size=16,text_rec_score_thresh=0.0)
layout = LayoutDetection(model_name='PP-DocLayout-S',device='cpu',cpu_threads=1,enable_mkldnn=True)
PY
```

新环境按实际venv/cache改路径。若官方网络下载失败，留存错误和失败状态，恢复后重试；不要退回其他模型。上例下载动作本次没有重做，现存缓存的模型装载及预测已实跑。记录权重hash，不能只记“v5”。

## 推理参数和结果

实际配置来源是2026 `run_ocr.py`：CPU、2线程、MKLDNN开启；文档方向分类/去畸变/文本行方向均关闭；检测最大边1800、`max`限制；识别batch16、score阈值0保留低置信度供复核。早期部分教材最大边1600、CPU4线程；复用旧成果不重跑以统一设置。新版包装器线程2，若另调参数则另建版本并验证。

环境：`PADDLE_PDX_CACHE_HOME`、`XDG_CACHE_HOME` 指向同cache，`HF_HOME=cache/hf`，`OMP_NUM_THREADS=2`。`PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True`跳过源可用性探测，不等于下载任意模型或证明权重可信。

```sh
python .agents/skills/textbook-ocr/scripts/ocr.py infer \
 --work /workspace/book_work_NEW --pages '6-8,18' --kind both \
 --python /workspace/ocr_work/venv/bin/python --cache /workspace/ocr_work/cache \
 --det-limit 1800 --timeout 300 --retries 1 --workers 1
```

- `--kind raw|layout|both`；`--pages`省略仅处理该work已确认范围。
- `--workers 1|2` 控制独立页/类型任务并发。历史持久加载两个worker较快；新包装每页独立进程会重复加载模型，以支持超时终止和隔离，不能宣称相同吞吐。
- `--timeout`是每次子进程总时间，含模型初始化；`--retries 1`表示初次+一次重试。逐次日志保存`review/NNN_<kind>_attempt*_时间戳.log`；结果仅成功且结构校验后发布，失败没有正式JSON。已存在且合法的结果直接复用，不依据文件存在就重用坏数据；坏文件不自动删除，另存新revision/调查。
- raw由`.predict(image)[0].json`解析 `rec_texts,rec_polys,rec_scores`，保留原enumerate ID，再按`(round(y0/7),x0)`排序。此顺序**只是几何候选**，多栏和二维数学须视觉复核。文本、四点多边形、外接框、原始置信度保留；final的新文本不沿用score作为“正确率”。
- layout存原模型res对象，几何坐标与全PNG像素对应；任何标签只是候选。

## 能力限制

识别模型并不可靠输出表格单元格/合并单元格、分数二维关系、上/下标、竖式列位、空框与运算符间距。不要把文本序列、横竖线检测或模型的`table`标签当成已重建表格。保留full scan、bbox、raw和本地数学区域literal transcription；`cells:null`、`latex:null`在旧Wiki中是刻意未实现，并非遗漏了一个可自动填充的字段。下游用原图判断结构，本Skill不求解。

## V2 PDF重建/上传的实际依赖

普通Git上传依赖`git`与已经认证的`gh`，不需要GitHub Token写入配置。PDF侧继续用主Python的PyMuPDF1.26.6、Pillow13.0.0和numpy2.3.5，增加实际已经使用的`opencv-contrib-python==4.10.0.84`。本次新入口没有安装或更换任何包：主Python通过`--opencv-site-packages /workspace/workbook2019_paddle_env/lib/python3.12/site-packages`追加加载兼容OpenCV，路径是本环境的实际复用示例，不应硬编码到新机器。

新机器可以在具备上述主依赖的解释器安装相应OpenCV wheel；这条空环境安装路径本次未执行。不得把Paddle解释器当成已经具有fitz/jsonschema。字体默认系统Liberation Serif/Sans与DejaVu Sans，可在render config的font_paths覆盖；脚本缺字体会明确失败，不静默用不支持西里尔字母的字体。CJK字体兜底用PyMuPDF内置china-s；所有实际用到的字体必须通过嵌入和复制测试。未附带模型权重、Python环境和系统字体二进制；实际模型及环境hash仍随验证记录保存。
