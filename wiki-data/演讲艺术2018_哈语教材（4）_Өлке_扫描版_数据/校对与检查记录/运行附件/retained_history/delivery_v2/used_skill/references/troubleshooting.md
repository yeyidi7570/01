# 历史问题、恢复及未自动化部分

|现象/证据|实际处理及安全恢复|
|---|---|
|Drive不能下载，LFS取到pointer，浏览器提示主机未连接|这不证明OCR文件不存在。检查本地真实PDF头/大小/hash；Drive原链接与用户授权只作来源。登录HTML/下载错误不能当PDF。当前Skill无Drive下载服务，不保存凭据；另取得可读文件后prepare。|
|新chat找不到旧venv/work|仓库归档脚本及最终数据是主要证据；work绝对路径仅当前环境。按models建立环境，原文件按真实目录定位，不能宣称后台仍在跑。|
|缓存缺模型或包默认v6|显式指定v5两个模型名和官方模型目录；仅缺失时官方SDK下载；记录实际hash/依赖。不可自动换识别模型。|
|旧脚本已有文件就跳过，等页图无限等待|新infer先验合法JSON和源PNG hash；缺图直接失败。timeout含初始化，失败日志留存，`--pages N --kind raw/layout`单独重试；不删除旧坏结果去伪装续跑成功。|
|会话中断、父Popen退出导致子进程消失|工作文件/日志是事实。必须wait进程结束，查各页成功产物及检查结果，复用成功页只补缺失页。当前包装器等待所有线程/子进程；不声称它具备跨会话持久调度服务。|
|模型结果坐标越界/低score/原图空白|低score保留待核；越界检查报错，不静默截框。查看原图，确认模型/缩放/旋转坐标，另建新revision做有理由的修正。空白/封面无正文可能合法，不强造识别行。|
|两轮不一致或双方都漏字|主Agent必须全页看图；compare只列候选。无明确决定assemble拒绝。未识别/不可辨处保留uncertainties，不以语言猜补原文。|
|旧主审日志与final不完全一致|末期修字符可能仅写final。采用保留的逐页final；旧日志用于解释历史，不重新默认选B覆盖final。|
|全文混入Latin或上标/单位乱|按原图检查正文与公式语境；Latin变量、ISBN、专名可合法。不要用全局Latin→Cyrillic或删除空格/连字符脚本“修正”数学。|
|原生PDF复制乱码|历史math2023p3有Type1 glyph/ToUnicode修复；只对已核实字体映射适用（如/kartdes→қ）。`get_text`非空不是正确；留原生字典/原图，不能全书套未知映射。|
|复杂表格/竖式OCR顺序错|保留full PNG和数学/表格bbox，literal transcript标明不可靠部分；不生成无证据cell/LaTeX。下游视觉切分处理二维结构。|
|重建PDF文字双影|历史熵tile把正文当图，与重绘文字叠加。2026改为版面候选+密集彩色源图、主审覆盖。不是OCR数据错误；不得因此删原页图。|
|目录页数字被拉宽、版权双栏连起来|历史PDF渲染修为源字形局部图、拆分双栏、混合字号拟合/保留QR。是按书适配，通用OCR worker不执行。|
|数学空框被当空白删，运算符移动|历史保留27个公式行的原区域和page158两个向量框；详见blank_formula_repairs。OCR文本与原图仍一起交付，不能因可复制文本无□就判图中无空框。|
|PDF压缩很慢/需重建交付|旧`garbage=3/4`可能极慢，某些版本选1。此Skill不提供通用重建PDF保证；按原书渲染器独立验证，字体嵌入、逐页渲染、可复制特殊字母另检。|
|export已存在、profile配置冲突|保护行为。保留旧目录和人审记录，新建revision/新目标再运行；不rm历史来解除保护。相同输入replay可以原样复用。|
|Wiki schema要求corrected_pdf但只完成OCR|交付已有五类容器+源PDF/原图；handoff临时适配。不要伪造Wiki，不把source_pdf冒充corrected_pdf，不改下游正式JSON。|

## 仍由 Agent/人工执行

- 书脊定位、异常扫描/旋转判断、原书缺页/重复/错序语义核对。
- 两轮真正独立的视觉校对、原图放大、复杂数学/单元格关系辨认、主审裁决、读序确认。
- 人类教师确认只能由实际人类完成；没有则如实待核。
- 新书源下载权限/恢复，模型首次网络下载和新平台环境安装并未在本次空机复建。
- 完整可搜索PDF重排、字体/清污/可复制核查属于历史存在但按书适配的额外流程；不假装此Skill已泛化自动排版。
- 课程/Module/Subtask/独立知识说明、图表语义、KLP等由下游，不由OCR端顺带生成。

## 新 chat 如何调用

在包含本仓库的workspace打开新Codex chat；`.agents/skills/textbook-ocr/SKILL.md`按仓库Skill结构提供，frontmatter含name/description，agents/openai.yaml含界面提示。支持仓库Skill自动发现的客户端会列出`textbook-ocr`，用户可写`使用 $textbook-ocr ...`。列表若在会话启动时缓存，重开chat/重载workspace；**不能承诺当前客户端立刻热加载**。通用兜底：明确要求“读取 `.agents/skills/textbook-ocr/SKILL.md` 并按照它处理……”，Agent先读实际文件再执行，不依赖旧对话记忆。

## V2交付恢复

- **默认Git index出现大量D**：曾见于no-checkout filtered检出。不要add -A、commit -a、reset清别人改动。新版commit入口用隔离GIT_INDEX_FILE从origin/main建树，只放本书两个新增路径；本地fixture已模拟默认index含D和无关暂存文件。
- **PDF复制测试通过但页面缺字/遮挡**：实际RU4的24/53/77页出现过。必须看最终渲染；按原图修拟合/保护区，必要时只保留局部段落源图+真实文本。新配置新run，原候选保留，不能把程序成功当视觉通过。
- **旧PDF配新final**：finish检查每页输入指纹，package/publish比较final对象指纹与PDF报告；选正确final版本重新渲染或导出，不修改raw来凑验证。
- **gh传PDF报 transform: short source buffer**：当前包装器的二进制通道问题已实际遇到。公开仓库01使用已经实证的固定commit raw URL流式读取，再校验下载字节和SHA256。网页能打开不等于文件已验证。私有仓库不冒称此入口已验证。
- **远端main前进/push拒绝**：保留本地文件，fetch后从新origin/main重建隔离追加提交，另存新commit报告再普通push；不force、不回滚别人提交、不覆盖同名数据。
- **GitHub50MiB警告**：是建议值。普通Git单文件100MiB是当前入口的硬停止线，不能因此删原图、压缩成不可读、偷偷改成LFS指针或改Release交付。
- **凭据候选命中**：停止，不上传、不自动删除原始文件；只报告文件路径和类型，不把完整疑似Key打印到日志。新脱敏副本需要保留排除说明与新hash，获得任务所需授权后再交付。
- **只缺一页重建**：用同一未改变的config、原图和final，在同一run指定缺失页render；已存在页拒绝覆盖。配置或文字变更则新run，不能拿旧输入指纹伪造复用。
- **缺OpenCV/字体**：先核对models中的实际环境；不要将Paddle环境误当成有fitz。可追加兼容的已有site-packages或按记录安装；字体缺失显式报错，不能将方框字当合格文字。
