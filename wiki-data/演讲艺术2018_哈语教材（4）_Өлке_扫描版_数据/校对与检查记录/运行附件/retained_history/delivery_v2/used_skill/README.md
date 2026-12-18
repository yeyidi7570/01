# textbook-ocr V2 完整交付版

这是已有Skill的独立新版。旧Skill和已交付ZIP未修改。

解压后将整个`textbook-ocr/`放入教材仓库`.agents/skills/`。新Codex Chat使用`$textbook-ocr`，首先读取SKILL.md和仓库AGENTS。完整操作见references/quickstart.md。

本版增加：实际PDF重建函数及可传参入口、版本指纹/逐页渲染检查、既有五类数据包组装、仅本书新增文件的隔离Git提交、受当前用户授权控制的普通push、远端树/大小/Git blob核对和PDF实际下载SHA256。实际历史源码、依赖函数和成功交付证据一起保留；新入口与历史原脚本清楚区分。

不会自动完成：两轮独立看图校对、主审、图形/字体选区、逐页视觉验收。不会执行语义切题、KLP、Base、答案或更改正式Wiki。已有用户授权不反复确认；本次只改Skill和打包，没有发布新教材。

不附带Paddle权重、Python运行环境或字体二进制，恢复方法见references/models.md。已验证的是公开GitHub仓库01的普通Git交付；私有二进制下载、LFS、Release不是已验证入口。

validation/delivery_validation.md列出本次三页真实回放、Git本地安全测试、既有远端只读复核及限制。references/historical中的原脚本含绝对路径和原书专用坐标，只用于追溯，不能对新书直接执行。
