# 实际验证记录

日期：2026-11-30（客户端Asia/Shanghai）。来源仓库HEAD为`e9716f9aee7d3cf7143acde663cf78b8d4dc4980`。未commit/push、未改历史教材或下游正式数据。

## 盘点与环境

- `inventory.json`：开始时逐书实测清单，17本、2379个PDF页、2379张完整页图，五类数据容器页数逐书一致；还列出工作区实际脚本hash和记录路径。不是全文重新校对，源PDFSHA是记录值，未对17本全部重新hash。
- `scripts/inventory.py`后来在只读源库上再次执行到`/workspace/textbook_ocr_skill_validation/inventory_recheck.json`，同样得到17/2379/2379；命令`python .agents/skills/textbook-ocr/scripts/inventory.py --repo . --output <NEW报告>`可复核。原快照保留不覆写。
- `environment.json`：实际主Python、Paddle venv、包版本、三个已缓存官方模型文件hash。通过`scripts/environment.py --python /workspace/ocr_work/venv/bin/python --cache /workspace/ocr_work/cache --output <NEW报告>`生成。

## 三类页（直接查看完整扫描，回放保留数据）

教材：`数学2026_哈语学生_哈语教材（4-1）_АЛМАТЫКІТАП`，源172页，SHA256 `3fa35838314afdad9cbdeeb1a2b8075011f2b7d3e9d030d1605114a83823d9af`。

|PDF页|印刷页（原图可见）|所验证内容|raw行数|final保留记录/有效行|结果|
|---|---|---|---:|---:|---|
|6|4|普通哈语正文、数字与单位；断词；插图完整保留|69|75 / 74|回放五类JSON、源映射、schema、重渲染逐像素一致|
|18|16|8个竖式、进退位小字、正文与“记住”区域|69|77 / 48|rawID均保留；数学区域及原图交接通过，未称二维结构已自动还原|
|119|117|博物馆表格、4列/表头多行、正文及公式混排|80|81 / 80|完整图与bbox通过；未伪造结构化cells或替换Latin专名|

三个PNG均1190×1684，按新prepare的Matrix(2,2)重渲染后**完整像素一致**；不是只比缩略图。完整源图由主Agent本次实际直接查看。PNG SHA、逐次命令和返回值在`results.json`，其绝对路径指本次工作区，不要求新chat保有这些临时目录。

本次运行是复用已保留的raw、round1/2和final，**不是重新做三页独立两轮校对，也不新增人类通过记录**。PDF页18的竖式列位和页119表格cell关系仍需下游视觉结构化，不能从通过JSON检查推断语义正确。

## 实际命令及结果

```sh
python .agents/skills/textbook-ocr/scripts/validate_replay.py \
 --dataset 'wiki-data/数学2026_哈语学生_哈语教材（4-1）_АЛМАТЫКІТАП_数据' \
 --output /workspace/textbook_ocr_skill_validation/finalrun --run-inference
```

退出码0，`results.json`保存命令、原图hash、样本计数、schema和接口检查。这个脚本默认只支持已记录2026配方的6/18/119回放；其他书需用本书实际参数，不能把样本检查当通用语义证明。

- 实际额外对页6运行`PP-OCRv5_mobile_det`+`cyrillic_PP-OCRv5_mobile_rec`，约5.600秒；`PP-DocLayout-S`约2.678秒（含各自初始化），均首次尝试成功。原数据没覆盖，新结果仅在隔离prepared目录，未称新raw优于final。
- 同一页再infer：两类均`reused_valid`、attempts=0，未重新推理。
- 页18故障注入`--timeout 0.001 --retries 1`：两次超时、退出非零、不生成正式raw JSON；这是测试故障，不是教材本身识别失败。
- 重复replay逐文件hash一致；冲突渲染参数、已有export目录被拒绝。
- 重复ID、越界bbox被拒绝；未填写的主审模板不能assemble；原样Wiki通过现有wiki.schema.json。
- 三页导出原有五类容器/逐页格式、全PDF与完整PNG。临时scans/pages合同和图片SHA/尺寸检查通过；不造lesson/module骗过下游render。
- 最后对当前版本再次执行`check --require-final`退出0，无样本warnings/uncertainties；仍输出`textual_accuracy_not_proven:true`、没有重新确认human。

## 合成兼容性回放

另外实际运行`review.py assemble`，所有决策值用保留final作兼容性oracle，而非再跑独立校对。主Agent本次已看三张原图。产物仅在新的candidate_final目录，没有写回保留final。`assemble_replay_check.json`记录三页**每条行的id/text/bbox与保留final完全一致**。

具体回放脚本保存在`replay_assembly.py`；它是验证专用，不用于新教材“生成校对”。在新运行根目录已有`validate_replay.py`产物、且实际检查原图后，可用`python .../validation/replay_assembly.py --run-root <run_ROOT> --scans-inspected`复放；候选输出必须不存在。不能用它的保留final输入规避新书第二轮盲校对。

## 额外安全故障注入

`python .agents/skills/textbook-ocr/scripts/safety_tests.py --work /workspace/textbook_ocr_skill_validation/finalrun/replay --output /workspace/textbook_ocr_skill_validation/safety --python /workspace/ocr_work/venv/bin/python --cache /workspace/ocr_work/cache`。

实际在全新的临时复制品中测试：缺PNG被拒绝；错误review rawID被拒绝；final新增待核sentinel在检查输出完整保留；坏raw JSON推理入口拒绝且原坏文件字节不动。源work所有文件hash前后相同。详情见`safety_results.json`。

## 自动化边界和未经验证项

- prepare/infer/检查/export/handoff可程序执行；视觉两轮、裁决、原书缺页/重复语义和人类确认不能由这些脚本保证。
- 本次没有全书重OCR、没有新一轮教师确认、没有重建PDF、没有测试新机器首次下载/安装、没有验证自动书脊分割（未实现）。
- 只验证下游扫描/页面合同，不把它宣称为完整segmentation render成功；课程内容结构属于下游。
- 可搜索重建PDF历史检查/修复有证据，但当前通用入口没有泛化该排版能力。
