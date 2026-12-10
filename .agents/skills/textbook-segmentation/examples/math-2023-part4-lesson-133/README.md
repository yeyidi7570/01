# 哈语数学 2023 四年级第 4 册 · 第 133 课 Base 交付示例

第 133 课《双重不等式》，PDF 与印刷页均为第 13–15 页。第 15 页 6А 的操作指令保存在原有 `m06:sub-01:prompt`。对象依旧直属 6А，后面接题目正文和含空格的路线图。第 13 页保留算式卡、空白答案表与数轴，第 14 页保留星座材料和所用数轴。

- [课次 JSON](content.json) 保存 12 个已确认的指令、双语字段、稳定 ID 和来源坐标。审核状态为 `pending_review`。
- [来源清单](source.json) 记录原扫描、裁片、原始内容和[译文原件](translations/original-zh.json)的路径及 SHA-256。原扫描与裁片可在[冻结 Release](https://github.com/yeyidi7570/01/releases/tag/math-2023-kk-grade4-part4-v4.1)中取得。
- [Base 登记项处理结果](instruction-review.json) 包含 6А 的原始定位和确认后的节点。[待核清单](pending.json) 记录第 4 题混排、原书数值关系、续页页眉差异及课末提示的适用范围。
- [校验结果](validation.json) 记录结构、Base 契约、来源与原对象对照及断网审核页的测试结果。中文续页标题按扫描页眉译为「解双重不等式」，译文原件另行保留。

从 `01` 仓库根目录执行。

```sh
skill=.agents/skills/textbook-segmentation
example="$skill/examples/math-2023-part4-lesson-133"
python3 -B "$skill/scripts/check_base_delivery.py" \
  --content "$example/content.json" \
  --pending "$example/pending.json" \
  --source "$example/source.json"
```

解压 Release，用 `source.json` 中的页图路径写出 `scan_asset_id → 本地页图路径` 的扫描清单，再用 [render 和 check](../../references/tools.md) 生成中哈离线页。该示例是独立的修订候选，Base 的正式归档另行处理。
