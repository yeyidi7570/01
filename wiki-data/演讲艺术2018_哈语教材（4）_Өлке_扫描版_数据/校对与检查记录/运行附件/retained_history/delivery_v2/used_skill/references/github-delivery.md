# GitHub 完整交付：实际采用的方法

已验证项目目标是 `yeyidi7570/01`。实际位置：

```text
仓库根/<完整原书名>_OCR.pdf
wiki-data/<完整原书名>_数据/
  来源/<完整原书名>.pdf
  来源/页面/<完整原书名>_页NNN.png
  <完整原书名>_{原始OCR,第一轮校对,第二轮校对,最终校对,版面分析}.json
  逐页数据/...
  来源映射.json
  README.md
  校对与检查记录/...
  <完整原书名>_checksums.json
```

正文PDF、原始PDF、逐页完整原图和五类数据一同保存。不是Release，不上传到退休档案仓库，不修改catalog、Wiki、Base、KLP或以前教材。发布后只报真实验证过的链接。

## 授权与任务范围

用户本轮要求“按以前方式OCR并放GitHub”，或会话中已授权该书发布，可直接完成必要提交和普通push，不重复索要确认。仅检查、改Skill、打包、离岗盘点等任务不授权上传教材。`push --publish-authorized` 是执行者根据现有授权设置的操作开关，不代表每次都要再问用户。本次补Skill仅打包，未发布新内容。

脚本没有硬编码Token，也不读取/打印凭据。复用已登录的 `gh`；`gh auth status` 只核对账号和作用范围，不打印token。网络Git调用使用之前真正用过的每命令 `credential.helper=!gh auth git-credential`，不改全局Git配置。没有权限或联网失败应报告真实阻塞，不能说已经上传。

## 本地完整数据包

先完成 `pdf-reconstruction.md` 的程序检查和真实视觉复核，再按选定final版本组装：

```sh
python "$skill/scripts/package_delivery.py" --work "$work" --final-dir final \
 --run-dir "$render_run" --assembly-dir /workspace/本书_delivery_assembly_NEW \
 --output-dir /workspace/本书_delivery_NEW \
 --source-mapping "$work/review/page_source_mapping.json" \
 --readme "$work/dataset_README.md"
```

最后两个参数有真实文件时才加；没有来源映射时按原图SHA和已确认配置生成同形映射，印刷页缺失置null，不凭PDF页索引推算。没有README时生成客观的最小说明。脚本复制/链接到新兼容视图，使core export读取选定final修订，既有final保持原样。完整Skill、实际配置、渲染检查图、逐页统计和视觉记录纳入运行附件；原work的review附件仍保留。输出仍是既有五类容器/逐页格式，不建立新教材权威schema。

新产生的checksums逐一记录文件相对路径、大小和SHA-256，不自包含。`package_delivery.py`只对新export计算；不对已经完成/发布的数据包原地重算。

## 预检 → 隔离提交 → 普通push

```sh
repo=/workspace/已有教材仓库
# 已有本地检出优先复用。新机器确需clone时用用户指定仓库；不自行建仓库。
gh auth status
git -C "$repo" remote -v
git -C "$repo" status --short
# 已授权发布后刷新远端；只读盘点任务不执行此发布流程。
git -C "$repo" -c credential.helper='!gh auth git-credential' fetch origin main

python "$skill/scripts/publish_github.py" prepare \
 --dataset "$dataset" --pdf "$pdf" \
 --pdf-report "$render_run/pdf_validation.json" \
 --visual-report "$render_run/visual_validation.json" \
 --repo "$repo" --repository yeyidi7570/01 --branch main \
 --record-dir "$publish_run"
python "$skill/scripts/publish_github.py" commit \
 --preflight "$publish_run/preflight.json" --output "$publish_run/commit.json" \
 --message 'Archive complete textbook OCR, source pages and independent reviews'
# 查看commit.json中的真实commit和改动范围，再执行已经获得授权的普通push。
python "$skill/scripts/publish_github.py" push \
 --commit-record "$publish_run/commit.json" --output "$publish_run/push.json" \
 --publish-authorized
```

prepare校验：

- origin必须与明确的 `owner/repo` 一致；不擅自切换仓库或改origin。
- 原名、五类容器范围、原件SHA、每页完整PNG映射及SHA、全部文件checksums。
- PDF必须与当前final逐页对象指纹一致，并有同版本实际视觉声明；不能拿旧PDF配新JSON。
- 文件不能达到100MiB；超过GitHub直接Git文件限制就停，不裁掉内容，不默改到LFS/Release。历史71.86MiB PDF超过50MiB建议值但低于100MiB，普通push成功；建议警告不等于上传失败。
- 源数据包不得含符号链接/路径穿越；检查已知Token、私钥、API Key等模式。任何疑似真实凭据都先停，只报告文件位置，不输出完整值。模式通过不等于穷尽证明。
- Git基线或本地已有同名书文件则拒绝覆盖；新书只新增两个指定路径。修订既有发布物需另定新版本路径，不能绕过此保护。

commit使用**独立GIT_INDEX_FILE**和read-tree/commit-tree，不依赖当前默认暂存区。曾用no-checkout/filtered检出时默认index出现大量D，绝对禁止`git add -A`、`git commit -a`或把默认index中的删除带入交付。新入口对新增文件集合、Git blob哈希和文件大小逐个检查；默认index、HEAD和其他文件不变。已有无关本地改动不应被清理或误提交。

push前fetch，若远端已前进，会停止保留本地结果，不force、不reset他人提交。刷新后使用同一preflight、新的commit报告文件重建追加提交（脚本会再核对远端不含本书），查看后普通push。不能覆盖旧commit报告或在未解释冲突前反复重试。

## 远端内容复核

push返回成功仍不是完整交付。取得 `commit.json` 的完整40位SHA后：

```sh
python "$skill/scripts/publish_github.py" verify-remote \
 --repo "$repo" --repository yeyidi7570/01 --branch main --commit "$commit_sha" \
 --pdf-path "${book}_OCR.pdf" --dataset-path "wiki-data/${book}_数据" \
 --pdf-report "$render_run/pdf_validation.json" \
 --output "$publish_run/remote_verification.json"
```

1. 读取指定commit的GitHub root/tree及数据目录子树；树被截断则停止，不能把部分列表算完整。
2. 每个数据文件和PDF的名称、数量、大小、Git blob SHA-1与本地真实字节比较，防止漏文件、LFS指针、过滤器换行或错误路径。
3. 按**固定commit**实际流式下载公开raw PDF，计算真实下载字节数和SHA-256，与本地重建验证结果一致。不能只看HTTP200或网页存在。
4. 检查该commit仍在目标分支历史中；main后来有别人的合法提交，不要求永远等于本书commit。

准确表述：全部文件做了远端Git内容hash/大小比对，PDF另做实际下载SHA-256；不能声称重新下载并逐个计算了所有数据附件SHA-256。SHA-256清单本身也经过远端blob核对。

实际回放中，尝试用当前`gh api`包装器传二进制PDF得到`transform: short source buffer`。最终仍用历史实际成功的`urllib`流式raw方法，并已再次验证75,351,158字节和SHA。**这一下载入口验证的是公开仓库01；私有仓库二进制下载、Git LFS和Release附件流程未在新版入口验证，遇到时要另行完成受权下载和内容校验，不能宣称已支持。**

## 最终交付给用户

远端校验全部成功后，使用报告中的三个固定commit链接：PDF下载、完整数据目录、commit。中文简报实际页数/范围、两轮AI校对状态和必要待核限制；沿用完整原文件名加`_OCR`，不擅自英文简写。不要只提供Cloud临时绝对路径，并把用户打不开的临时路径当长期交付。

若仅本地完成：明确“尚未上传”，提供当前确实可下载的文件或实际位置，解释阻塞。若只push未完成远端校验：明确“已推送，远端内容尚未校验完成”。原始工作区成果至少保留到远端文件完整核验后；本Skill不自动删任何原始数据。

真实成功记录见 `../validation/delivery_history/remote_verification.json`，commit `15bebff46f1d09b15e5cbe6d81361c3aa71d5726`：85页，1157数据文件+PDF，PDF75,351,158字节，SHA-256 `2a0230b8f20b3e187aab42de7fa6a89c6cee197a5a46763a88a2d35d85d1dbde`。这是旧交付证据，不是这次创建的新提交。
