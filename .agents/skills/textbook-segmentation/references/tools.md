# 通用脚本接口

以下命令在 Git 仓库根目录执行。Python 3.11+。从原扫描生成新界面需要 Pillow，复用已有资源的界面升级无需安装 Pillow。脚本不执行 OCR，视觉判断、原书课次定位和人工依据由 Codex 核实。

```sh
tool=.agents/skills/textbook-segmentation/scripts/lesson.py
python "$tool" plan --book "$book" --lessons '2,5-8' --catalog "$catalog"
python "$tool" render --content "$data" --scans "$scans" --output "$new_stage"
python "$tool" refresh-review --lesson-dir "$existing_lesson"
python "$tool" refresh-review --lesson-dir "$existing_lesson" --output "$new_stage"
python "$tool" check --lesson-dir "$new_stage"
python .agents/skills/textbook-segmentation/scripts/check_base_delivery.py \
  --content "$new_stage/content.json" --pending "$pending" --source "$source_manifest"
python "$tool" compare --old "$previous_content" --new "$new_stage/content.json"
```

- `plan` 是只读盘点，列出现有文件、复用或重跑候选及审核记录哈希。根据真实目录与正文建立导入目录 JSON，顶层为 `lessons` 列表，每项含正整数 `number`、`title_kk`、按顺序列出的 `pdf_pages`、逐页对应的 `printed_pages` 和非空 `boundary_evidence`。可选 `label` 保存原书课号或合编号（如 `"6–7"`），`number` 为首课号。目录中的课号范围不得重叠。按 6、7 或 6–7 请求都只计划同一个切割单元。PDF 页码始终为一基。单课或范围的初查可先省略 `--catalog`，但输出的空边界不能用于切割。`all` 要求已确认的目录。`--rerun` 只标记候选，不写入归档。
- `render` 以含双语字段的待审核 JSON 和扫描清单为输入，在一个尚不存在且父目录已存在的暂存目录写出三件套。扫描清单是 `scan_asset_id → 路径` 的 JSON 对象，相对路径从清单所在目录解析。支持 PNG、JPEG、WebP。裁图按 `crop_assets` 从同批扫描生成。新交付从 `content.json` 读取 `lesson.title_zh` 与对象及单元格的 `text_zh`。课名译文待核时，在 Lesson 保留 `review_flags`。复现旧版时可加 `--translations "$zh_aux"`，兼容其 `title`、`theme`、以对象 ID 为键的 `objects` 及 `对象ID#code` 复核提示。已有译文原件按原字节随交付归档。保持教材数据原字节。由 `book.language` 选择原文审核页，`kk` 对应 `review_kk.html`，`ru` 对应 `review_ru.html`，带脚本或地区的语言标签按主语言选择，如 `kk-Cyrl`。省略时沿用旧版哈语默认行为。已交付的 `text_kk`、`title_kk` 等原文字段和反馈键继续兼容。修订时传入 `--prior-review` 指向未经改写的提交原件。教材 `review_revision` 保存 `source_version`、提交 SHA-256、来源对象 ID、经对照确认等同的对象 ID，以及已处理的旧问题记录 ID。两份 HTML 内嵌同一原始记录包。
- `refresh-review` 比较两种语言产物与当前共用模板。若已一致，报告 `current` 并跳过。审查旧包的内嵌数据、资源与双语一致性后，复用其原有裁图、扫描、译文与审核历史生成候选。省略 `--output` 只检查。暂存目录含原字节的 `content.json` 供验证，发布时只归档本次生成的两份 HTML。对仍用 `review_kk.html` 的早期俄语包，`refresh-review` 可读旧页并暂存新的 `review_ru.html`，应保留旧包。教材版本与稳定 ID 保持原样。同语种的审核存储键沿用原值。旧俄语包从 `kk` 入口切到 `ru` 时，由审核员在旧页导出浏览器草稿，再在俄语页导入；旧反馈保留原语言和记录 ID。
- `refresh-review --current-review` 可预载已归档的同版本审核记录。传入的包只包含当前版本的 `records`，原有历史继续从归档页面读取。明确通过的聊天确认可以作为带来源和原话的独立记录归档。
- `check` 验证并输出统计，覆盖数据身份和结构、页坐标、标签/表格/关联、OCR 建议引用、两版内嵌数据/资源/行为完全一致以及基本离线壳和体积。默认执行跨 Module 或跨 Subtask 的材料引用规则，与 `render` 和 `refresh-review` 一致。只读检查采用旧材料规则的已归档文件时，可指定 `--allow-legacy-material-links`，其余关联校验仍生效。旧 V4 单对象界面使用 `--allow-legacy-review` 只读检查。新交付使用默认严格校验。结构校验无法判断漏译、抄录准确性或题目是否漏切，另做 [人工和浏览器实测](review.md)。
- `check_base_delivery.py` 是新交付的 Base 验收入口。它验证内联译文、作答指令直属归属、顺序、重复指令、原书定位、待核记录和译文原件哈希。采用[交付示例](../examples/math-2023-part4-lesson-133/README.md)中的 `source.json` 与 `pending.json`。无待核项时传空数组文件。视觉上判定指令范围、译文正确性和图片用途仍依赖原书核对。
- `compare` 以稳定 ID 报告相同、改变、删除和新增的对象。`--old` 兼容旧版范围内的材料关联，`--new` 执行当前规则。该命令不猜测拆分/合并对象的对应，也不迁移反馈。
- 图示重绘是独立校验，`check` 仍用于结构和双语配套检查。按 [重绘验证](redraw.md) 在隔离目录调用匹配图形类型的确定性绘图脚本，输入只包含冻结数据和绘图代码。

## 通用审核界面使用的数据合同

- 图片是否提供必要信息，需要在切割时将原图与对应题干或说明人工对照。`check` 校验图对象、裁图和关联等数据约束。图中是否有数字不作为保留判据。
- 顶层含 `data_version`、`review_status`、`book`、`source`、`schema_rules`、`lesson`、`pages`、`crop_assets`、`ocr_suggestions`。必要时添加坐标系、计数和证据元数据。使用一个明确稳定的复核版本。每个 `page` 有 `id`、`pdf_page`、`printed_page`、`width`、`height`、`scan_asset_id`、`scan_path`，可提供 `scan_sha256`。
- `lesson` 包含 `id`、`number`、`title_kk`、`title_zh`、`review_status`、`pdf_page_range`、`printed_page_range`、`boundary_evidence`、`units`、`content_order` 和 `teaching_links`。 `schema_rules.instructional_note_badges` 记录经原书确认的标签。
- `units` 及嵌套 `elements` 的必需字段为 `id`、`parent_id`、`type`、`review_status` 和 `page_refs`。有子项时列出直接子项 ID 的 `content_order`。位置包括 `pdf_page`、`printed_page`、`scan_asset_id` 和像素 `bbox`。常见可选字段有 `text_kk`、`text_ru`、`text_zh`、`role`、`module_number`、`subtask_label`、`scope_ids`、`review_flags`；复核提示含 `code`、`description_kk`，可用 `description_zh` 保存对应的中文提示。
- `crop_assets` 以资源 ID 映射到上述定位；对象使用 `crop_asset_id`。图片使用包含 `description_kk` 和关系证据的 `structured_description`。表格使用 `row_count`、`column_count`、`header_rows` 和 `cells`，单元格含 `id`、零基 `row`/`column`、`rowspan`/`colspan`、`header`、原文字段、`text_zh` 与定位，可用 `printed_text_kk` 或 `printed_text_ru` 保留原印刷分行。竖式使用 `vertical` 的 `upper`、`lower`、`operator`、`result` 和必要位置/等价式字段，复杂公式保留精确版面表示及原图。
- 教学关联是课内平铺的 `teaching_links`，须有 `id`、`parent_id`、`from_id`、`to_id`、`type=teaching_link`、`relationship`、`rationale_kk`、`page_refs`、证据和状态。OCR 建议包含 `id`、`object_id`、`category`、`reason_kk`、定位、状态、`source_lines`（含 `line_id`、`raw`、`existing_corrected`）、建议值及必要的结构更正。对象用 `ocr_suggestion_ids` 反向指向建议。确保页面抽查能追到源行。
- `vertical.layout` 提供有序的 `columns`（含列 ID 和可选的十进制数位 `place`）、带角色的 `rows`、单位符号表 `units`、原题的结构化运算 `given`，以及可选的标题下缩进 `indent_em`。每格用 `column`、`kind`、`value` 或 `span` 表示数字、单位、符号、横线、留空或标记。审核页面按此布局渲染，原文字段提供可读转写，`crop_asset_id` 保留对照证据。旧数据可继续使用原有的上下行字段。
- 多加数用多行 `lower_operand` 表示。长除法用 `layout.kind = long_division`，按原图记录被除数、除数、商、各次部分被除数与减法、余数、竖线、横线和确实印出的标记。保留原书省略的步骤，不能自行补出教材未展示的行。
- 同一 Module 中独立于 Example 的一组练习用数，可用 `exercise_input_ids` 按印刷顺序引用其连续的直属 `number_bank` 文字对象。审核页独立标示该组，各数字保留自己的对象 ID 和审核记录。

共用模板位于 [assets/review](../assets/review/)，从仓库 V4 连续问卷实现抽取。书级旧生成器仅用于复现历史案例。连续竖式可在 Example 中使用 `worked_sequence`，以 `steps` 引用原顺序中的直接子项，并提供整组裁图、关系及哈语简述。其中文参考以 `对象ID#worked_sequence` 提供。
