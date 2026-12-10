---
name: textbook-segmentation
description: 对指定教材的单课、课次范围或整册逐课执行原书视觉切割、逐题原文校对与 OCR 修订建议、结构化 JSON 和中文／原文双语离线审核，并按指定方式验证和交付。用于新课切割、复用已有切割或保护人工反馈的重跑。主观教学标签、习题或答案生成属于其他阶段。
---

# 教材逐课切割与归档

## 输入和范围

- 结构化教材用于 AI 检索、理解题目和参考生成同类题目。视觉切割以保留实际教学内容为准，原书版面由来源扫描提供。
- 接受 `book`（仓库中的完整教材目录名）、`lessons`（正整数、闭区间、逗号列表或显式 `all`）、`rerun`（默认否）。课号是原书真实顺序，合编号（如 6–7）匹配同一个切割单元，保留原书显示课号及稳定 ID。省略课号时先做只读盘点，范围不能从上下文确定时再确认。只有用户指定全册时才用 `all`。
- 使用仓库根目录的 Git 检出。默认仓库是 `yeyidi7570/01`。按用户指定的仓库和分支执行，核对远程后复用已有检出；只暂存本次文件。保留原始 PDF、扫描、OCR、校对、Wiki、历史实验及人工反馈。
- 默认交付第一阶段切割。按用户指定范围交付本地 HTML、逐课归档或整册 Release。用户提供人工反馈并请求修订时，可交付第二阶段的待复核版本，保存原始反馈与初始切割。KLP、Difficulty、Question Type、习题/答案生成、正式已审核内容及最终知识库属于后续流程。
- 用户明确要求在切割后或对外部题库标注题型时，使用[题型标注规则](references/question-types.md)中的统一词表和判定规则。
- 处理 Textbook Base 教师端导出的 KLP 或题型反馈时，按[网站标签反馈](references/publish.md#网站标签反馈)核对课次和版本。教师只填写发现问题的题。
- 若本次任务只是创建、安装、列出、预览或验证 Skill，只做对应的只读或合成验证。加载 Skill 本身不启动教材处理。

## 新交付规则

从更新后的下一批新交付开始执行，包括纳入该批的复用课次；历史交付继续按原版本保存。[Base 录入规范](https://github.com/yeyidi7570/textbook-base/blob/main/base/README.md#教材中文译文)及[第 133 课交付示例](examples/math-2023-part4-lesson-133/README.md)用于核对上游交接。仅更新 Skill 时无需迁移、重跑或重新发布教材。

- 在 `content.json` 的同一稳定对象中保存原文与中文参考译文。哈语用 `text_kk`，俄语用 `text_ru`，中文用 `text_zh`，课名中文用 `lesson.title_zh`。表格单元格、选项及图注在各自结构内保存译文。
- 学生需要直接执行的原书指令使用 `type: "text"`、`role: "instruction"`，归入实际受指示的 Module 或 Subtask。复用相同已切节点，保留 ID、阅读位置及原书页码。
- 指令与正文混排、双语段落无法对应、译文冲突或原页不可辨时登记待核，记录课次、题号、对象 ID 和印刷页码，保留原图定位与已知信息。
- 册次或单课交付清单声明 `translation_storage: "inline"` 及 `translation_origin: "reference"`，保留已有 `translation_status`。交付清单保留源文件、配图、已有译文原件和审核状态。原件沿用原字节，来源和版本可追溯。用 [内容规则](references/content.md#双语字段与待核) 和 [交付规则](references/publish.md) 逐项验收。

## 执行

1. **盘点来源和课次。** 检查 `git status`、remote、当前和远程分支，读取 `structured_textbooks/README.md` 与目标书 README。查找仓库实有的原始 PDF/原图、原始及最终校对 OCR、版面、Wiki、既有切割和通用脚本。以原书目录、课号、标题、页眉和相邻页确认边界，分别记录 PDF 一基页码和印刷页码。目录与正文冲突时保留证据并标待核，不能猜补。阅读 [内容规则](references/content.md)。
2. **确定复用或重跑。** 按 [脚本接口](references/tools.md) 运行 `scripts/lesson.py plan`。按课号排序，逐课推进并记录实际校对进度。既有数据有同一来源版本的逐题校对和结构验收证据时可复用。仅有 OCR、预审裁片或结构校验结果时，按实际缺项补核。仅更新界面时使用 `scripts/lesson.py refresh-review` 检查两种语言是否已是最新版。过时的页面在暂存目录生成并验证，归档时只替换两个 HTML。缺文件先查可复用来源；遇到身份或版本冲突，按 [重跑与归档](references/publish.md) 暂存候选版并处理。显式 `rerun` 也须保护反馈。
3. **视觉核对和结构化。** 优先把现有 OCR 与原图对齐；只为缺失或不可靠的区域补识别。保留 Lesson、Module、独立 Instructional Note、子题、Badge、元素阅读顺序、跨页、页坐标、教学证据和不确定项。按 [内容规则](references/content.md) 在临时目录生成或复用统一的待审核 JSON，将校对后的中文参考译文写入对应原文对象。逐题对照原书核实俄语、哈语等原文与中文参考的完整性，检查图、表和公式的二维结构。按原书题号和页码记录逐题结果及待核项。
   逐张结合题干或独立教学说明判断图片的必要性。省略后仍可理解并完成任务、教学说明也无信息损失的配图留在原扫描中，结构化 JSON 无需图对象、裁图或情境描述。
   教学关联中的 `uses_as_material` 用于明确引用其他 Module 或独立材料，也用于同一 Module 内一个子题明确引用另一个子题中作答所必需的材料。题目与自身材料的归属由父子结构保留。`supports` 仍表示独立说明提供知识或方法。
4. **生成离线审核页。** 新切割通过 `scripts/lesson.py render` 默认使用新版逐元素审核模板。书级历史生成器用于复现历史产物。中文版与原文版（当前支持哈语、俄语）由同一数据、资源和逻辑生成。按 [双语审核](references/review.md) 检查翻译、卡片、审核状态与导入导出。
5. **验证和归档。** 运行 `scripts/lesson.py check` 和 `scripts/check_base_delivery.py`，对照原图人工走查，并实际用断网浏览器测试两个语言版本。对可确定性重绘的必要图示，按 [必要图示重绘验证](references/redraw.md) 冻结第一版数据，仅用结构化数据绘图，再与原图比较并修正。逐题校对与离线校验均完成后，按交付范围将 `content.json`、`review_zh.html` 和原文审核页（`review_kk.html` 或 `review_ru.html`）归档到 `structured_textbooks/<完整教材名称>/01_segmentation/lesson_XXX/`。若为人工反馈修订，将提交原件和新版本放入第二阶段。填写该书 README 的真实进度。按 [重跑与归档](references/publish.md) 验证本地或远程交付。整册发布前以原书核对课次、正文页和题目，并冻结交付包。远程交付受阻时报告当前本地和远程状态。
6. **逐课报告。** 给出真实课号、标题、PDF 与印刷页、Module/Note/OCR 建议数量、主要疑点、交付路径，以及适用的 Commit SHA、分支、推送或 Release 核验结果。范围任务汇总真实完成与剩余课次。逐题校对、结构与离线程序校验、教师复核和 Base 导入分别记录。

[仓库及 V4 参考案例](references/repository.md) 提供目录入口、历史实现和调用示例。案例数据不能充当新课模板输入或审核完成凭证。
