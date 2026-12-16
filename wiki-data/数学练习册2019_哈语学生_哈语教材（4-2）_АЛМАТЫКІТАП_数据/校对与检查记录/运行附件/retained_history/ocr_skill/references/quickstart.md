# 新教材最简操作

先由用户给PDF、完整书名、语言和范围，或确认`all`。例：

> 使用 $textbook-ocr。PDF是 `/workspace/输入教材.pdf`，完整教材名为……，语言为哈萨克语，先处理PDF第6–8页；复用已有有效成果，输出到 `/workspace/新教材_OCR_revision1`。不要发布。

新chat先读Skill、仓库AGENTS和catalog：若已存在相同PDF/已完成这些页，直接验证复用，不走新识别。下列是**没有已有成果**时的命令模板（替换占位路径和完整书名；不是本次又跑新书）：

```sh
tool=.agents/skills/textbook-ocr/scripts/ocr.py
review_tool=.agents/skills/textbook-ocr/scripts/review.py
pdf='/workspace/输入教材.pdf'
book='完整原书文件名_保留年份语言册次出版社'
book_id='稳定的新书内部ID'  # 已有书必须沿用catalog中的ID
work='/workspace/新教材_OCR_revision1'
paddle_python='/workspace/ocr_work/venv/bin/python'
cache='/workspace/ocr_work/cache'
python "$tool" inspect --pdf "$pdf"
python "$tool" prepare --pdf "$pdf" --book "$book" --book-id "$book_id" \
  --language kk-Cyrl --pages '6-8' --scale 2 --retain-native --output "$work"
python "$tool" infer --work "$work" --kind both --python "$paddle_python" \
  --cache "$cache" --det-limit 1800 --timeout 300 --retries 1
```

上述2倍/1800是2026配方的起点，须先查看试页，不覆盖其他书的既有像素配方。模型/依赖缺失先按models恢复；infer不偷偷下载替代模型。

**此时不能自动宣称校对完成。** 按quality模板启动两个互不泄漏的多Agent分页轮次，实际看图，分别写入`$work/round1/NNN.json`、`round2/NNN.json`。新Agent第二轮使用空上下文，只传原图/raw/格式规则。然后：

```sh
python "$review_tool" compare --work "$work" --output /workspace/主审_revision1
# 主Agent看完整原图和差异裁图，填写模板副本decisions.completed.json；不能自动复制一轮当裁决。
python "$review_tool" assemble --work "$work" \
  --decisions /workspace/主审_revision1/decisions.completed.json --output "$work/final"
python "$tool" check --work "$work" --require-final --report "$work/review/check_revision1.json"
# 完成人工/Agent视觉检查，保留无法确认项目。程序通过不代表人类确认。
python "$tool" export --work "$work" --output /workspace/交付_revision1
python "$tool" handoff --dataset "/workspace/交付_revision1/${book}_数据" \
  --output /workspace/下游临时输入_revision1
```

人工/Agent步骤是流程的一部分，当前没有无人值守“整书自动校对”命令。两个已审轮次、真实主审和final缺一时不能export；可停在raw并报告实际状态。修订不能覆盖旧final，使用新work/revision；无需为失败一页重跑整书。

已有书最短是：

```sh
python "$tool" replay --dataset "$existing_dataset" --pages '6-8' --output "$work_NEW"
python "$tool" check --work "$work_NEW" --require-final --report "$new_check"
python "$tool" handoff --dataset "$existing_dataset" --output "$temporary_handoff_NEW"
```

最后交付“原PDF+完整PNG+raw/final/轮次/版面候选+映射+待核及运行记录”，由下游视觉分课分Module。无需新PDF重建时不造Wiki；本Skill也不自动commit/push。
