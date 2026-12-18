# 真实流程、证据和操作

## 证据边界

本 Skill 建立时的仓库 HEAD：`e9716f9aee7d3cf7143acde663cf78b8d4dc4980`。只读盘点 catalog 内 **17 本、2379 个 PDF 页面、2379 张完整页图**，每本五类合并容器页数均与 Wiki/原 PDF 数一致。盘点不是全库文字重新验收，也没有逐页重算所有历史 PDF 的记录哈希。完整列表、尺寸分布、工作区脚本 SHA-256 和日志位置见 `../validation/inventory.json`。

优先可在新 checkout 读取的证据：

- 仓库 `wiki-data/README.md`、`wiki-data/catalog.json`、`wiki-data/wiki.schema.json`。
- 2026 哈语数学第一册 `<B>_数据/校对与检查记录/处理脚本/<B>_{prepare,run_ocr,run_layout,compare_reviews,assemble_final,export_data,publish_prepare,render_book,validate_delivery}.py`。
- 同目录 `<B>_主审裁决.json`、`<B>_交付验证.json`、`<B>_render_adjustments.json`、`<B>_blank_formula_repairs.json`、`<B>_real_text_objects.json` 等实际修复证据。所有文件必须先按真实目录列出，不猜路径。
- 五类逐页和合并 JSON、原 PDF、全页 PNG 及 Wiki 的 provenance。
- 现有 `.agents/skills/textbook-segmentation/SKILL.md` 及 `references/{tools,content,repository}.md`，下游接口已对照。

当前机器补充证据（不是另一台机器必然存在的依赖）：
`/workspace/{math2026p1_work,math2026p2_work,mathru2023p1_work,kazakh2019_work,ocr_work,math2023p3_work}`。
2026 工作目录的 prepare、OCR、layout、两轮 round1/2、主审、final、渲染/复制检查真实存在。`math2023p3_work/native_unicode.py` 修复部分原生字体的 ToUnicode；`ocr_work/api_ocr.py` 是带相对导入的供应商实现副本，**不是可直接启动的 OCR API 服务**。

历史代码有硬编码工作路径/总页数、未核验即跳过已有文件、OCR 等待页图不设上限、主审缺项默认选 B 等局限。新 `scripts/` 固化模型和 JSON 形状，新增显式范围、哈希复用、无覆盖、超时重试和显式裁决。不得将新增能力描述成所有旧书已经执行过的检查。

## 数据流

```mermaid
flowchart TD
  A[原 PDF / 来源 URL 与 SHA-256] --> B[检查页数 尺寸 旋转 原生文字 范围]
  B --> C[完整原页 PNG + 页码/像素/来源映射]
  C --> D[PP-OCRv5 检测 + 西里尔识别 raw]
  C --> E[PP-DocLayout-S 候选区域]
  C --> F[第一轮多 Agent 视觉校对]
  D --> F
  C --> G[全新多 Agent 独立第二轮]
  D --> G
  F --> H[主 Agent 看原图 比较/裁决 + 未决项]
  G --> H
  H --> I[final 保留 raw ID/原文/位置]
  I --> J[结构检查 + 必需的视觉复核]
  C --> J
  E --> J
  J --> K[既有五类 JSON + 全原图 + PDF + 运行/检查记录]
  K --> L[临时 scans/pages 接口 + 下游教材视觉切分]
  M[既有有效历史成果] --> N[按来源/范围验证后原样复用]
  N --> J
```

## PDF 与图像

1. 从实际目录、上传文件或用户提供来源获得 PDF。Drive 登录页、错误 HTML、Git LFS pointer 都不是 PDF；用文件头、PyMuPDF、页数、长度、SHA-256 确认。来源 URI 只记录用户提供的非秘密链接，不保存 cookies/token；`prepare --source-uri` 可记录。
2. `inspect` 提取真实页面 rect、rotation、原生文字是否非空。**有文字层不代表 Unicode/阅读顺序可靠**，须与页面渲染和复制结果对照；必要时 `--retain-native` 保存字典供检查，不能直接替代 final。
3. 2026 两册：PyMuPDF `page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)`，约 144 DPI，第一册实际 1190×1684（594.96×841.92pt）。历史 PDF 自带原始 raster 可能为1415×2000；交付页图是历史实际渲染尺寸，不偷换成该嵌入图尺寸。
4. 旧书参数：阅读训练册920×1446；数学2023哈语第一册993×1418；哈语2019第一册994×1418、第二册1002×1418；多本其他2023数学/俄语992×1418。以 inventory、原 prepare、Wiki 实测为准，不能把这些尺寸硬套未知书。固定像素配方是 `Matrix(W/page.rect.width,H/page.rect.height)`；仅四舍五入不符时 Pillow LANCZOS 修到目标尺寸。
5. 新书尚无历史参数时先少量复杂页试运行，2026的二倍配方只是已验证起点；观察小字和数学清晰度，记录实际采用值。用户有指定分辨率则按授权试验并记录，不无依据换掉旧图。
6. **完整页图必须保留**，含页眉/页脚、装饰、作答区和空白页。页图阶段不去边、不阈值二值化、不清除装饰。重建 PDF 的去黑边或图形裁剪是额外衍生流程，不能覆盖下游原图。
7. 当前脚本不做自动纠偏、自动旋转判断、透视/展平、真实书脊检测或分割跨页。PyMuPDF 按原 PDF rotation 显示并记录 rotation；若显示仍错，由 Agent 检查后生成新衍生版本和坐标变换。跨页扫描保留原扫描页，若用户要求单页分割，实际查看书脊后建立父扫描/左右子页及变换映射，未做完不得声称自动支持；不要中点机械切开。已有原图仍交付。
8. 内部工作文件 `original/001.png`；交付 `来源/页面/<完整B>_页001.png`。PDF页一基NNN至少三位，超过999正常扩展；`pdf_page_index=n-1`。印刷页如封面、目录、罗马页及无页码可为 null/原书标签；不统一用 `n-2` 推算。
9. 检查范围内每页唯一映射、总源页数和处理页列表、PNG尺寸/哈希、重复像素报警、原 PDF checksum。相同空白页可能合理；自动检查不能证明原扫描本身未漏印一页，需目录与连续内容视觉复核。

## 工作目录与续跑

```text
work_NEW/
  source_profile.json   # 原PDF身份、范围、语言、rendering
  pages_profile.json    # PDF页/尺寸/旋转、PNG尺寸/哈希
  original/NNN.png      # 原始完整页
  original/NNN_existing.json  # 可选原生文字字典
  raw/NNN.json
  layout/NNN.json
  round1/NNN.json
  round2/NNN.json
  final/NNN.json
  review/               # 实际阶段记录、推理逐次日志、检查、裁决
```

只复用相同 PDF哈希、范围与图像参数；范围不相同用新revision，再逐页验证复用。缺页才识别；不因一页失败重跑全书。`infer --pages '18' --kind raw` 可单独恢复。进程需等待任务结束，不能把父进程退出当成功。不得同时让两个命令写同一工作页；文件最终发布使用不覆盖的原子硬链接，失败产物和日志保留供诊断。

`replay` 读取实际 Wiki 路径核验源PDF、PNG尺寸，比较合并/逐页内容后优先逐页原字节复制，老数据没有逐页文件时才展开合并对象；不会重新OCR。旧 layout 缺 page 字段，按已核对的全量 Wiki 页顺序对齐，仅页数一致才允许；自定义稀疏/乱序 layout 不可盲用此规则。

## PDF 重建的边界

历史确实额外制作了原尺寸PDF、嵌入字体、局部原数学图形和可搜索文本，做过逐页渲染/复制与特殊字母检查。2026用过 source graphic+Unicode 单次转写避免碎片；修过空框、目录字宽和版权页双栏。**这些是按书适配、Agent视觉修复后的历史脚本，不是通用全自动排版能力。** 本 Skill 标准入口止于可靠 OCR 数据和原图交接。若用户另要重建PDF，再明确实施该阶段并检查，不把OCR export当成已经交付PDF。现有Wiki必须引用真实的重建PDF，不能为了满足schema编造路径或把source冒充corrected。

## V2补充：后来真正使用的完整交付链

早期OCR-only盘点保持上文历史含义；后来2019练习册已实际增加PDF重建和GitHub交付。新版入口与历史证据分开保存，不把后来能力追记成早期已自动化。

```mermaid
flowchart TD
  A[原PDF与来源SHA] --> B[完整逐页PNG与页码映射]
  B --> C[PP-OCRv5 raw / PP-DocLayout-S候选]
  B --> D[第一轮多个Agent直接看图]
  C --> D
  B --> E[第二轮全新Agent直接看图]
  C --> E
  D --> F[主Agent看原图逐项裁决final]
  E --> F
  F --> G[本书图形/字体/局部保留配置]
  B --> G
  G --> H[可见PDF文字+矢量+局部图像]
  H --> I[尺寸/复制/嵌字/来源版本检查]
  I --> J[Agent逐页对照原图与渲染修复]
  J --> K[原PDF+完整PNG+五类数据+映射+待核/运行记录]
  K --> L[已授权后仅新增本书的隔离Git提交]
  L --> M[普通push]
  M --> N[远端全文件名/大小/Git blob与PDF实际下载SHA]
  N --> O[固定commit的PDF/数据/提交链接]
  K --> P[原图+raw/final+行ID/bbox交下游segmentation]
```

D/E/F/G/J是实际Agent看图与判断，脚本不自动完成。L/M仅在用户已授权发布的任务执行；修改Skill或打包时不执行。N成功不证明OCR逐字正确。实际入口见pdf-reconstruction.md、github-delivery.md和quickstart.md。
