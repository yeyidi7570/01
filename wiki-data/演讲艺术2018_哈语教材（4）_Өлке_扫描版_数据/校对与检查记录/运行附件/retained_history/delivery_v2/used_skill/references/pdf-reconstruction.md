# 实际 PDF 重建与逐页验收

本节来自2019俄语数学练习册四册实际交付，重点证据是第四册85页。原脚本原样保存在 `historical/ru4/`，依赖函数原文在 `historical/runtime_helpers/`，SHA在 `../validation/delivery_provenance.json`。**历史脚本带有书名、85页、坐标和绝对路径，不能直接运行于其他书。** 新增的 `scripts/rebuild_pdf.py` / `rebuild_engine.py` / `pdf_primitives.py` 将同一算法改为参数入口；新入口只做三页回放验证，不冒称已重新处理所有历史书。

## 输入准备

前提：完整原图、raw、layout、两轮独立校对、主审 final 已齐备。仍使用 `page/width/height/lines/id/text/bbox/poly/source_line_ids`，不重新OCR，不生成课程/题目结构。支持 `--final-dir final_v2` 选择修订版，原 final 保留。脚本以配置、原图及 final 指纹阻止跨版本混用。

1. 主Agent直接看每页原图，确认方向、页号、插图、公式、表格、答题区、印刷文字字体。校对 subagent 的交流语言按用户要求；本Chat一直使用哈语任务和交流，俄语原书文字照录俄语。第一轮可另存 `review/graphics_aN.json`：`[{"page":14,"regions":[{"bbox":[...],"reason":"..."}]}]`；空白选择圆存 `review/empty_circles_aN.json`：`[{"page":14,"circles":[{"center":[x,y],"radius":r}]}]`。第二轮不读取这些第一轮判断。
2. 合并这些已经看图选定的区域：

```sh
skill=.agents/skills/textbook-ocr
python "$skill/scripts/select_graphics.py" --work "$work" \
 --graphics-output "$work/review/source_graphics_selected.json" \
 --circles-output "$work/review/empty_selector_circles.json"
python "$skill/scripts/rebuild_pdf.py" init-config --work "$work" \
 --output /workspace/本书_render_config.pending.json
```

文件已存在会拒绝覆盖；可直接复用已核对的记录。合并脚本只检查坐标/合并记录，不具备视觉选区能力。

3. 复制pending为新reviewed配置并手工按原图调整。`source_pages_reviewed` 只填写**实际直接看过**的PDF页码。配置字段：

|字段|含义|
|---|---|
|book_id / source_pdf_sha256|绑定本书原件，禁止跨书套配置|
|source_graphics|按PDF页号字符串索引的bbox列表：必要插图、几何图、表格、复杂公式、手写印刷样例等局部原图|
|exact_text_crops|难以保持字形或发生重叠/遮挡的局部文字段落，配final文本对象；先修适配，必要时保留原图|
|source_strips|需准确保留的淡水印、页角文字条；按本书实际像素测量，不默认切掉|
|full_page_image_pages|只允许已确认的封面/纯图页；不能把正文全页扫描伪装成重建|
|empty_selector_circles|原书空白勾选圆的中心/半径；不把已有标记洗掉|
|font_paths|覆盖R/B/I/BI、SR/SB/SI/SBI、U字体路径；默认Liberation Serif/Sans、DejaVu Sans，CJK兜底来自PyMuPDF|
|font_overrides|`{"14":{"原行ID":"B"}}` 等；依据原图明确粗斜体，不能按语义猜|
|max_font_size_px|字形拟合的上限，默认40来自已跑书；大标题按原图调整，不强制缩成正文|
|edge_cleanup_px|默认2像素来自实际清理；原图边缘有内容时设0，不能擦去原书内容|
|printed_page_numbers / page_roles|可选、仅填写视觉确认值，用于来源映射；缺失则null/未分类，不推算印刷页|

bbox是**完整PNG像素**，非PDF点或缩略图坐标。旋转/跨页书脊分割不在此渲染器自动能力内；先按真实来源记录变换，不得直接套本书936×1230尺寸。尚未验证的版式须先做代表性试页，不无条件推广到新书。

## 实际重建算法

- 从原图采样字形、颜色和文字区域，用嵌入Unicode字体绘制可见PDF正文；行bbox和相对位置保留。字宽/字号通过源字形拟合，字体度量近似，不承诺完全同字形。
- 保留已人工/AI看图标定的局部插图、复杂数学、短标签、淡字和表格；这些区域仍写入字面文本对象供检索复制，二维结构以原图为依据。不把扁平转写称作可计算公式/真实表格cells。
- 从去字后的底图量化颜色、提取轮廓作矢量背景，恢复可靠的青色网格、黑色表单横线/框。仅保留必要局部图像；不能仅整页扫描加隐形文字。
- 原始完整PNG仍在数据集交付，重建清理不改原PDF或PNG。空白答案、自评、签名及未勾选区域不填。
- 每页重建文件、新PDF、报告都拒绝覆盖。修复使用新run目录：可重新渲染该范围，或在经过指纹验证后显式复用未变页面；当前入口不自动跨run拷贝。

```sh
# 主Python需fitz/Pillow/numpy/OpenCV。当前环境可复用兼容的Paddle site-packages，见models。
python "$skill/scripts/rebuild_pdf.py" render --work "$work" --final-dir final \
 --config "$config" --run-dir "$render_run" \
 --opencv-site-packages "$opencv_site"
python "$skill/scripts/rebuild_pdf.py" finish --work "$work" --final-dir final \
 --config "$config" --run-dir "$render_run" --output-dir "$pdf_output"
```

`render --pages '14,24,74'` 仅用于已确认work范围中的指定页；断点续跑指定缺失页。`finish`必须包含整个work已确认范围，按原PDF相应页面的尺寸和方向合并。部分范围PDF在报告中 `full_book:false`，不能称全书已完成。文件名为完整原名加 `_OCR.pdf`。

## 检查和真实视觉复核

`finish`实际检查：原件SHA、每页原图/final/config指纹、页数/尺寸、全部非空final行是否能从PDF提取（比较时只去空白）、字体嵌入、意外大于85%页面积的正文整页图。逐页1.25倍渲染并输出四页一张的检查图。字符计数包含俄语和哈语特殊字符，但字符没在原文出现时，计数为0不算丢字。还须直接看对应字形，计数不是准确率。

可运行辅助横线检查：

```sh
python "$skill/scripts/delivery_validation.py" --work "$work" --run-dir "$render_run" \
 --opencv-site-packages "$opencv_site" --output /workspace/本书_横线检查_NEW.json
```

这是原图对渲染图的启发式连续性检查；空白、页边和文字框已尽量排除，误报需视觉判定，不能据此补画原书没有的线。

**程序结束后，执行者必须逐页查看原图和渲染图，必要时放大。** 真实历史问题包括：RU3一处数学替换误带相邻题干ID；RU4第24页说明文字被遮挡、第53页“латинского алфавита.”被邻行遮挡、第77页相邻OCR碎片拟合重叠。主Agent按原图用局部保留修复；未改写文字。不能只检查复制成功而不看可见页面。

完成实际查看后才记录：

```sh
python "$skill/scripts/rebuild_pdf.py" record-visual --run-dir "$render_run" \
 --reviewer '实际执行者标识' --reviewer-type AI \
 --notes '实际检查范围、修复及仍待核的具体位置'
```

这个命令只是记录执行者声明，不会替你看图；禁止在流水线中紧接finish无条件调用。无具名人类确认，状态一直为AI/未人工确认。PDF变化后视觉记录失效，需重新检查对应版本。
