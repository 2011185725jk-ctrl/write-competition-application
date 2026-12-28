# 安装、示例和开发命令

[返回首页](../README.md) · [本地案例库](case-library.md)

下面的命令在仓库根目录执行。日常使用直接向助手描述任务即可。

## 有哪些来源

[赛事目录](competition-sources.json)内置 **40 个赛事或平台入口、71 条相关资源记录，分为 14 类**。例如中国大学生数学建模竞赛、巴西信息学奥赛、FIRST、Kaggle、非洲工程创新奖、日本优良设计奖、戛纳电影节、世界中学生辩论锦标赛和 WorldSkills。目录不限定可查赛事，未收录的比赛可用原文名称和官网继续查。工具提供 14 种语言的检索短语，不自动翻译赛事名称。

- **主办方材料**。从主办方页面发现获奖稿、参赛表和模板附件，保存可获取的 PDF、DOCX、PPTX、XLSX。按内容校验文件，保留来源、版本线索和 SHA-256。
- **外部素材**。Crossref 查期刊记录，DataCite 查数据集，GitHub 查公开竞赛代码线索，Internet Archive 查档案文本，Openverse、Wikimedia Commons 和 NASA 查图片。选用哪些来源由任务决定。
- **自己的材料**。从本地图片、Word、演示文件和 PDF 找图，保留原始位置、周边文字和图片说明。支持可选 OCR、包含和排除关键词、宽度筛选及相同预览分组。
- **交付**。自动挑选与段落匹配的高清图，等比排版并附图源。可生成独立 Word 和 PDF 草稿，或在核对模板后定点填写 DOCX 副本。遇到授权不明、模板不匹配或没有原件的情况，保留缺口记录。

## 手动安装和快速体验

保留 Antigravity 使用的 `SKILL.md`，附 Codex 界面元数据。将整个仓库放入你的 Agent 支持的技能目录。下例使用项目级路径。已有副本请先核对本地改动。若要升级固定版本，请另存备份，再选择目标发布标签。

```bash
git clone --branch v11.6.2 --depth 1 https://github.com/2011185725jk-ctrl/write-competition-application.git .agents/skills/write-competition-application
cd .agents/skills/write-competition-application
```

完整版发布包包含 Python 工具，但安装技能本身无需运行 `pip`、下载获奖作品或读取你的项目。[直接练答辩](https://2011185725jk-ctrl.github.io/write-competition-application/defense/)不需要额外软件。

### 在独立环境里安装 Python 依赖

下面两组命令任选与你电脑对应的一组。在常规 CPython 3.12 至 3.14 环境，从完整版技能目录运行。`requirements.lock` 固定 15 个依赖，使用 [pip 哈希校验](https://pip.pypa.io/en/stable/topics/secure-installs/)和预编译包。已在 Windows x64、CPython 3.14 验证。清单还包含 PyPI 提供的多种 macOS 和 Linux 文件校验值，未逐平台实测。

若你的平台没有相应的预编译包，请换用受支持的环境。需要保留 Python 3.10 或 3.11 时，可审阅 `requirements.txt` 后在独立环境中手动安装兼容版本。该文件允许浮动版本，没有锁文件的精确校验，不会自动替你切换。

只生成选题清单时，看[免依赖的 Node.js 示例](project-review.md)。使用 Python 工具时，可在单独的工作目录创建环境，下面的示例从完整技能目录运行。用环境自己的 Python，可以省去手动激活。按[社区对安装步骤的建议](https://github.com/2011185725jk-ctrl/write-competition-application/pull/1)补充分平台示例。

Windows PowerShell

```powershell
python -m venv ../competition-env
../competition-env/Scripts/python.exe -m pip install --require-hashes --only-binary=:all: -r requirements.lock
../competition-env/Scripts/python.exe -m pip check
../competition-env/Scripts/python.exe scripts/quickstart.py
```

macOS / Linux

```bash
python3 -m venv ../competition-env
../competition-env/bin/python -m pip install --require-hashes --only-binary=:all: -r requirements.lock
../competition-env/bin/python -m pip check
../competition-env/bin/python scripts/quickstart.py
```

已使用独立环境时可沿用。新建环境请选择尚未使用的路径。`pip check` 检查依赖兼容性，运行示例后还应打开生成的 Word 核对图文。PDF 工具使用 [PyMuPDF 的现代导入名](https://pymupdf.readthedocs.io/en/latest/installation.html) `pymupdf`。Windows Word 预览只刷新目录页码，转换期间暂时关闭打开文件时的链接更新并在结束时恢复。对应接口见 [Word 链接设置](https://learn.microsoft.com/en-us/office/vba/api/word.options.updatelinksatopen)和[目录页码更新](https://learn.microsoft.com/en-us/office/vba/api/word.tableofcontents.updatepagenumbers)。

### 读取自己的文件

默认把任务和自己的文件放在同一个项目目录。照片单独存放时，可在运行 `prepare_submission.py` 时追加 `--input-dir ../photos`。共享案例库单独指定 `--library-dir ../case-library`。若官网不支持直接读取，见[在本机核对已保存的官方附件](auto-production.md#官网暂时打不开)。

### 用下载包安装

从同一个 [GitHub 版本](https://github.com/2011185725jk-ctrl/write-competition-application/releases/tag/v11.6.2) 下载 `write-competition-application.skill` 和 `SHA256SUMS.txt`。在下载目录运行下列命令，将输出与校验清单中同名文件的值逐字核对。不一致时停止，重新从发布页获取文件。

```bash
python -c "from pathlib import Path; import hashlib; print(hashlib.sha256(Path('write-competition-application.skill').read_bytes()).hexdigest())"
```

`.skill` 是 ZIP 压缩包。用 `python -m zipfile -e write-competition-application.skill competition-unpack` 解压到新目录。将里面含 `SKILL.md`、`requirements.txt`、`scripts`、`references` 和 `examples` 的整个 `write-competition-application` 文件夹放到技能目录。保留已有修改和私有库。需要 Python 工具时，再按上文创建独立环境并运行示例。缺少项目脚本时请重新取完整包，不要按模块名下载同名依赖。

### 先试一份可编辑的 Word

```bash
python scripts/build_docx.py examples/application-demo.json ../application.docx
python scripts/build_docx.py examples/business-demo.json ../business.docx
node scripts/review.cjs --demo robot --style mono --out ../print-copy
```

前两个示例由材料自动决定版式。最后一个用 Node.js 18 或更高版本生成黑白选题清单。`--style` 可选 `auto`、`scholar`、`technical`、`business`、`editorial` 和 `mono`。固定模板遵守主办方要求。[样张与下载](https://2011185725jk-ctrl.github.io/write-competition-application/samples/) · [版式设置](docx-workflow.md)

### 直接试用作品分析和立体排版

看[按正文绘图的示例](original-graphics.md)，不用准备 API 密钥。第一条生成三页工程稿，第二条读取双杯对照的短文，第三条把一个自定义零件模型绘成独立图片。

```bash
python scripts/prepare_submission.py examples/illustrated-job.json --offline --out ../illustrated
python scripts/prepare_submission.py examples/field-notes.md --out ../thermal
python scripts/generate_diagrams.py examples/section-bearing.json ../bearing.png
```

继续试用既有的作品匹配与排版流程。

```bash
python scripts/prepare_submission.py examples/engineering-job.json --offline --out ../engineering
python scripts/prepare_submission.py examples/modeling-job.json --offline --out ../modeling
python scripts/prepare_submission.py examples/study-awards.json --materials-only --out ../study
```

前两条离线运行，分别展示工程立体图和数模章节排序。第三条从日本统计中心获取两届政府奖作品，按正式出处和文件摘要核对样本。查看[分析流程和样例说明](award-learning.md)。PDF 渲染需要 LibreOffice 或 Windows Word，只有 Word 需求可加 `--no-pdf`。每次用空目录。

### 下载原件并排成 Word

```bash
python scripts/prepare_submission.py examples/heat-island.json --out ../heat-practice
```

[城市热岛练习](../examples/heat-island.json)会从主办方下载一篇公开的往届获奖论文，并按温度剖面、城市地形两个图位检索高清图。默认核查长边至少 1600 像素、短边至少 900 像素。程序用中英文关键词、说明和尺寸预选，Agent 看原图后再决定采用。网站可用性与结果随时间变化。PDF 和逐页预览需要 LibreOffice 或 Windows Word。

- 只下载素材可加 `--materials-only`。核对 `files/`、`index.html` 和 `manifest.json` 中的来源、用途与文件摘要。
- 更换为自己的项目时，由 Agent 创建任务配置。参见[官方模板示例、图库选择、离线重排和字段填报](auto-production.md)。公开原件只在项目私有目录保存。下载校验无法替代许可核对或安全审查。

### 目录与其他工具

**离线体验**。在仓库根目录生成可搜索的赛事目录，用浏览器打开 `dist/library.html`。收藏仅保留在当前页面，关闭前导出。

```bash
python scripts/competition_sources.py --out dist/events.json
python scripts/collect_materials.py --include dist/events.json --out dist/library.json --html dist/library.html
```

**联网搜集**。只发送明确给出的公开关键词。使用不同语言可重复指定 `--public-query`。不要把未公开的项目名、代码、个人信息或私有链接作为关键词。网络、地区和服务限流会影响结果，失败和零命中分别记录。

```bash
python scripts/collect_materials.py --providers crossref datacite github archive openverse commons nasa --public-query "urban heat island" --limit 5 --out dist/heat.json --html dist/heat.html
```

**检查提交文件**。按当届要求填写清单，参见[非 Word 检查示例](entry-checks.md)。支持 CSV 表头、记录数和 ID 集合，ZIP 成员，图片像素，文本词数和字符数，文件字节数及带 UTC 偏移的截止时间。内容、资格、署名和平台是否接受仍需复核。

## 中文申报书与立体图文

用[评审改稿示范](jury-review.md)把评分项落实到正文与证据。填写[官方 Word 模板](docx-workflow.md)或生成自主版式。图像先按[识图流程](visual-research.md)复核。图中是虚构教学示例。文字和表格可编辑，分层示意图由 [JSON](../examples/depth-demo.json) 重绘。

<details>
<summary>查看读码工位的立体分解图示例与生成命令</summary>

<p align="center"><img src="../examples/depth-demo.png" alt="读码工位的分层轴测图和测试对照表" width="620"></p>

```bash
python scripts/build_docx.py examples/depth-demo.json dist/demo.docx
python scripts/render_pdf_preview.py dist/demo.docx --pdf dist/demo.pdf --pages-dir dist/pages
```

导出 PDF 需 LibreOffice 或 Windows Word。中文图表需要可用的中文字体。按[工作区与验收记录](workspace.md)区分自动检查、人工核验和逐页审阅。
</details>

## 参与维护

新增比赛时在[目录](competition-sources.json)中提供原名、常用别名、地区、类型、检索语言及主办方的直接链接。不要写死当前截止日或默认资格。提交前运行离线测试。请勿提交个人材料、未公开作品、源文件索引、下载的往届作品或评审记录。打包内容不含测试目录。

```bash
python -m unittest discover -s tests -v
python scripts/pack_skill.py . --out dist/write-competition-application.skill
```

[全球赛制指南](global-playbook.md) · [MIT License](../LICENSE)
