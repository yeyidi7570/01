# 新Chat最短全程操作（V2）

将整个`textbook-ocr/`解压到项目`.agents/skills/`，新Chat可以说：

> 使用 $textbook-ocr。教材PDF为……，完整文件名为……，语言为哈语/俄语，范围为经确认全书/指定PDF页。优先复用已完成成果，输出到新目录。按此前方式生成可搜索PDF、原图和完整OCR数据；已授权上传到yeyidi7570/01，只新增本书路径，上传后校验远端并给下载、数据和commit链接。

若只本地处理或不要发布，明确写出。已有授权直接执行，不为脚本操作开关反复询问。仅维护Skill、打包、离岗任务不执行发布。先读SKILL、仓库AGENTS/README/catalog及Git状态，确认没做过同一本；下面占位路径须按实际替换。

## 1. PDF→完整页图→raw/layout

```sh
skill=.agents/skills/textbook-ocr
tool="$skill/scripts/ocr.py"
pdf='/workspace/输入教材.pdf'
book='完整原文件名_保留年份语言册次出版社'
book_id='已有book_id或稳定新ID'
work='/workspace/本书_OCR_NEW'
pages='all' # 仅在用户已确认全书时使用all
paddle_python='/workspace/已存在的Paddle环境/bin/python'
cache='/workspace/已存在的模型缓存'
python "$tool" inspect --pdf "$pdf"
python "$tool" prepare --pdf "$pdf" --book "$book" --book-id "$book_id" \
 --language kk-Cyrl --pages "$pages" --scale 2 --retain-native --output "$work"
python "$tool" infer --work "$work" --kind both --python "$paddle_python" \
 --cache "$cache" --det-limit 1800 --timeout 300 --retries 1 --workers 1
```

俄语用ru-Cyrl。环境/模型缺失按models恢复，不省略PP-OCRv5模型名称。已有数据先replay/check复用，**不要因为打开新Chat就重识别全书**。

## 2. 两轮独立校对→主审

按quality模板实际调用多个分页Agent两轮看完整原图；第二轮新上下文，不看第一轮。主Agent也看全部原图；原始OCR、AI建议、AI裁决、真实人类确认分开。无subagent能力则报告未完成，不能自动伪造。完成真实两轮后：

```sh
review_NEW='/workspace/本书主审_NEW'
python "$skill/scripts/review.py" compare --work "$work" --output "$review_NEW"
# 真实看图裁决，填写新decisions.completed.json；不能自动默认选择A/B。
python "$skill/scripts/review.py" assemble --work "$work" \
 --decisions "$review_NEW/decisions.completed.json" --output "$work/final"
python "$tool" check --work "$work" --require-final --report "$work/review/check_NEW.json"
```

## 3. 可搜索PDF→逐页渲染验收

第一轮看图的图形记录按pdf-reconstruction说明合并，再生成pending配置；每本书重新核对区域和字体：

```sh
python "$skill/scripts/select_graphics.py" --work "$work" \
 --graphics-output "$work/review/source_graphics_selected.json" \
 --circles-output "$work/review/empty_selector_circles.json"
python "$skill/scripts/rebuild_pdf.py" init-config --work "$work" \
 --output /workspace/本书_render_config.pending.json
# 根据原图填写新reviewed配置，source_pages_reviewed仅记录真正看过的页。
config='/workspace/本书_render_config.reviewed.json'
render_run='/workspace/本书_render_NEW'
pdf_output='/workspace/本书_PDF_NEW'
opencv_site='/workspace/已验证兼容的Paddle环境/lib/python3.12/site-packages'
python "$skill/scripts/rebuild_pdf.py" render --work "$work" --final-dir final \
 --config "$config" --run-dir "$render_run" --opencv-site-packages "$opencv_site"
python "$skill/scripts/rebuild_pdf.py" finish --work "$work" --final-dir final \
 --config "$config" --run-dir "$render_run" --output-dir "$pdf_output"
# 到此仅程序检查。实际逐页看原图/渲染图，修复后才执行下一条。
python "$skill/scripts/rebuild_pdf.py" record-visual --run-dir "$render_run" \
 --reviewer '实际Agent身份' --reviewer-type AI --notes '实际检查、修复和待核详情'
```

若主环境已有兼容OpenCV，省略`--opencv-site-packages`。原图坐标、印刷页、图形和封面均不能从旧书抄入。修复OCR使用新final版本；修复重建配置使用新render_run；同版本指纹检查阻止旧页面混用。`record-visual`不能作为自动测试后无条件声明，必须真正看图。

## 4. 按原格式完整导出

```sh
python "$skill/scripts/package_delivery.py" --work "$work" --final-dir final \
 --run-dir "$render_run" --assembly-dir /workspace/本书_assembly_NEW \
 --output-dir /workspace/本书_delivery_NEW
pdf="${pdf_output}/${book}_OCR.pdf"
dataset="/workspace/本书_delivery_NEW/${book}_数据"
```

已有实际来源映射/README时增加`--source-mapping "$work/review/page_source_mapping.json" --readme "$work/dataset_README.md"`。没有则来源映射的印刷页为空，不能编印刷页。数据包包含完整原PDF和PNG、五类容器与逐页文件、来源、运行/校对/待核/验证记录；真实PDF在独立同名文件中。不另造Wiki或改catalog。

## 5. 已授权的GitHub交付

```sh
repo='/workspace/已有教材仓库'
publish_run='/workspace/本书_publish_NEW'
gh auth status
git -C "$repo" remote -v
git -C "$repo" status --short
git -C "$repo" -c credential.helper='!gh auth git-credential' fetch origin main
python "$skill/scripts/publish_github.py" prepare --repo "$repo" \
 --repository yeyidi7570/01 --dataset "$dataset" --pdf "$pdf" \
 --pdf-report "$render_run/pdf_validation.json" \
 --visual-report "$render_run/visual_validation.json" --record-dir "$publish_run"
python "$skill/scripts/publish_github.py" commit \
 --preflight "$publish_run/preflight.json" --output "$publish_run/commit.json" \
 --message 'Archive complete textbook OCR, original pages and independent reviews'
# 核对真实新commit的范围；已有用户授权时直接继续。
python "$skill/scripts/publish_github.py" push --commit-record "$publish_run/commit.json" \
 --output "$publish_run/push.json" --publish-authorized
```

从`commit.json`读取真实SHA为`commit_sha`（不能填示例旧SHA代替新提交），然后：

```sh
python "$skill/scripts/publish_github.py" verify-remote --repo "$repo" \
 --repository yeyidi7570/01 --commit "$commit_sha" \
 --pdf-path "${book}_OCR.pdf" --dataset-path "wiki-data/${book}_数据" \
 --pdf-report "$render_run/pdf_validation.json" --output "$publish_run/remote_verification.json"
```

最后中文提供报告中的PDF、数据和commit三个链接，以及实际范围/待核限制。没有远端校验成功就不能称完整交付。此法验证公开仓库普通Git文件；私有二进制、LFS、Release另行验证，见github-delivery。

## 6. 下游读取

```sh
python "$tool" handoff --dataset "$dataset" --output /workspace/本书_handoff_NEW
```

下游textbook-segmentation读取完整扫描、raw/final、行ID+bbox、来源映射、版本和未决项。不要在OCR阶段生成Module/KLP/Base/答案。
