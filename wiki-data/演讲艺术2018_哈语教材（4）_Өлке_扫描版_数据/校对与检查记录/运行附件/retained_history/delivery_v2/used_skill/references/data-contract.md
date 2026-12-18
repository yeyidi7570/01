# 现有数据合同和下游接口

以仓库实际 `wiki-data/README.md`、`wiki.schema.json` 和实际逐页文件为准。本Skill不另建教材库schema，也不改正式数据。新source_profile/check/process只是工作/检查记录；handoff的scans/pages是下游已有临时接口。

## 输入和正式交付

`B`始终是完整教材basename，不含`.pdf`。禁止为了英文格式丢失中文/年份/语言/册次/出版社。已有book_id保持不变，例如2026哈语数学第一册为`math-2026-grade4-part1`，不能因filename更新重新编号。

```text
<B>_数据/
  来源/<B>.pdf
  来源/页面/<B>_页NNN.png
  <B>_原始OCR.json
  <B>_第一轮校对.json
  <B>_第二轮校对.json
  <B>_最终校对.json
  <B>_版面分析.json
  逐页数据/<五类中文标签>/<B>_页NNN_<标签>.json
  校对与检查记录/...
  来源映射.json
  README.md
  <B>_checksums.json
```

既有五类合并器都是：`schema_version:"ocr-page-bundle/1.0"`、`book_id`、`kind:raw|round1|round2|final|layout`、`page_count`、`pages`。原逐页对象不改形状。新增包装器在**检查元数据**记录`processed_pdf_pages`和`pdf_total_pages`，避免部分范围冒充全书；`page_count`只表示容器实际记录数，不重编号。export保留原PDF全书，PNG/逐页仅指定范围。原PDF哈希、实际页数、图像SHA、尺寸、处理状态、依赖/推理日志、校对未决项一并交付；历史附件作为历史证据归档，不变成人工确认。

已存在Wiki可以复用并用`wiki.schema.json`检查。其schema `textbook-wiki/1.0`要求真实`source_pdf`和`corrected_pdf`（path,sha256,page_count）。**本Skill的纯OCR export不生成假Wiki，也不更改catalog。** 原重建PDF尚未做时，按上述本就存在的OCR容器交付，下游直接读容器+原图。V2已补充真实PDF重建和既有五类数据包的发布入口，见pdf-reconstruction.md与github-delivery.md。完整交付不依赖新建Wiki；不自动改catalog或正式Wiki。历史发布器带按书绝对路径，仅作为出处保留，不直接运行于新书。

## 逐页字段

|阶段|实际字段和语义|
|---|---|
|raw|`page`一基PDF页、`width,height`PNG像素、`lines`；每行`id`字符串（原识别次序）、`text,bbox,poly,score`。新版新增来源provenance，不改旧raw。|
|round1/2|`page,corrections,additions,notes`；2026还常见`math_regions,uncertainties,review`。corrections键为raw ID，值为全行建议文本，`""`为建议删除误检。遗漏行additions含bbox,text,reason。math_regions含bbox,transcription,reason。|
|final|保留所有raw ID，包括停用空串；`raw_text`是原始识别行；`text`是裁决结果，新增`add_N/math_N`、source_line_ids、来源/原因、uncertainties。原score只代表raw。复杂区域可`source_graphic:true`，不说明公式语义已结构化。|
|layout|原模型对象，通常`input_path,page_index,boxes`；box有`coordinate,label,score`等。老数据page_index可能null；由真实顺序及原输入路径核验PDF页映射，不凭其中null推算新页号。|
|source_profile/pages_profile|PDF路径、来源URI(有则存)、SHA256、原总页数/范围、语言、图像参数、每页PDF点尺寸/旋转/PNG像素/PNGhash；印刷页为候选或null。|

坐标`bbox=[x0,y0,x1,y1]`，左上原点，完整PNG像素；不是缩略图坐标。PDF点坐标按实际比例转换，例如`x_pt=x_px*pdf_width_pt/image_width`，y同理；若另做旋转/裁剪必须保留变换，不能简单套比例。原识别点允许浮点。

Wiki页ID是`<book_id>:pNNN`，行canonical ID为`<book_id>:pNNN:l<raw_id>`；逐页raw/final ID仍为局部字符串。Wiki的source_line_id和source_line_ids保留旧源链接，不能因为补行改变其他ID。下游使用当前实际Wiki的canonical映射；没有Wiki时按同一规则在临时导入时生成canonical引用并附原局部ID，不能覆盖既有模块ID。

**读取优先级**：现有逐页最终校对 > 对应合并容器（应一致）> 历史主审记录对正文的推断。历史末期直接修final的字符不一定全部回写主审日志；不得用旧日志重建覆盖较新的final。raw用于追溯，不优先于final。

## 交给 textbook-segmentation

已核实下游 `scripts/lesson.py` 不做OCR，`render`也不能直接把raw bundle变成完整课：

1. 原PDF/来源及版本、完整PNG；现有Wiki中的`page.image`路径相对Wiki目录。不是`图片/版面裁剪`替代原页。
2. `*_原始OCR.json`、`*_最终校对.json`以及五类逐页JSON；独立轮次和主审/检查未决项；候选版面仅辅助。
3. `handoff --dataset ... --output NEW`输出下游既有`scans.json`：`{scan_asset_id:绝对原图路径}`；`pages.json`每页有`id,pdf_page,printed_page,width,height,scan_asset_id,scan_path,scan_sha256`。绝对路径便于本机直接运行，搬目录后重新生成或改成清单相对路径并验hash；不是联网图片。无既有Wiki确认的printed_page时为null，不能自造。
4. 下游`page_refs`应从这些数据取`pdf_page,printed_page,scan_asset_id,bbox`。`ocr_suggestions.source_lines`映射`line_id,raw,existing_corrected`；raw/final同ID连接，合成math/add的source_line_ids明确列出被替换原行，不用重复文本猜对应。
5. 下游后续才建立lesson.units、content_order、Module/Subtask、独立教学说明、Badge、表格cells与span、vertical.layout和必要视觉材料。不把Wiki.question_candidates/lesson_candidates/reading_order_candidate直接升级为已确认结构。OCR端不能填补KLP/type/difficulty。

## 已发现的兼容差异（不改正式数据）

- Wiki `pdf_page_number` vs 下游`pdf_page`，`printed_page_label` vs `printed_page`，`image_width/height` vs `width/height`，`image` vs scan映射：只在临时handoff适配。
- raw ID是页内值；下游需要稳定跨页source line ID：保留既有canonical ID或用上述规则补临时映射，不能改旧ID。
- OCR阅读顺序仅候选；下游content_order是视觉判断结果，两者不等价。
- OCR数学/表格没有可靠2D cells或竖式列位。原图+bbox+raw/final+未决项完整交付，下游重新视觉结构化，不伪造表格。
- 下游render需要人工/Agent建好的lesson内容、中文辅助文件和完整scan清单。handoff只验证原图及page合同，**不是一份能直接render的课**，不为通过检查造Module。
- 正式Wiki必填重建PDF，但OCR-only无此产物：复用已有OCR容器，不伪造Wiki，不改变schema要求。
