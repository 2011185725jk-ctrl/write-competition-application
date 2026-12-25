# 全球竞赛素材搜集与参赛助手

**write-competition-application · v7.0**　[English](README.en.md) · [技能入口](SKILL.md) · [素材搜集指南](references/collecting-materials.md) · [版本记录](CHANGELOG.md)

从找比赛、读赛题、找原始材料，到准备和复核参赛文件。适用于学生、教师、研究者、创作者、专业选手和团队。保留中文竞赛申报书和 Word 排版流程。以比赛实际要提交的内容为准。

| 我正在准备 | 可以直接交给 Agent 的任务 |
|---|---|
| 选比赛 | 我在巴西读中学，想参加信息学比赛。查葡语主办方原文，按能否个人报名、费用和最近截止日筛选。列出缺少的资格信息。 |
| 数学建模 | 找出 MCM/ICM 的官方历届题目、今年的说明和更正，区别赛题、获奖名单与公开论文。给文件原址和使用范围。 |
| 数据挑战 | 做城市热岛项目。找开放数据、论文、竞赛代码和说明图，按地表温度与空气温度分组，指出时间跨度、空间尺度和许可。 |
| 设计、摄影或短片 | 读征集简章，核对主题、首发、授权、AI 编辑、匿名和尺寸限制。先看我的作品，再找可供参考的往届展览。 |
| 机器人或现场技能赛 | 从规则与最新问答整理检查表，逐项对应部件、允许工具、检验方式及需要携带的材料。 |
| 创业或科技作品 | 对照本届评分表和检测记录，给出最关键的质疑、可替换段落和证据出处。按官方模板填报。 |

## 有哪些来源

[赛事目录](references/competition-sources.json)内置 **40 个赛事或平台入口、71 条相关资源记录，分为 14 类**。例如中国大学生数学建模竞赛、巴西信息学奥赛、FIRST、Kaggle、非洲工程创新奖、日本优良设计奖、戛纳电影节、世界中学生辩论锦标赛和 WorldSkills。目录不限定可查赛事，未收录的比赛可用原文名称和官网继续查。工具提供 14 种语言的检索短语，不自动翻译赛事名称。

- **主办方材料**。解析指定的公开网页或已保存的 HTML，找到规则、历届题目、结果和表格链接。可按明确的 PDF 原址保存允许归档的文件，核对格式、页数和文件指纹。
- **外部素材**。Crossref 查期刊记录，DataCite 查数据集，GitHub 查公开竞赛代码线索，Internet Archive 查档案文本，Openverse、Wikimedia Commons 和 NASA 查图片。选用哪些来源由任务决定。
- **自己的材料**。从本地图片、Word、演示文件和 PDF 找图，保留原始位置、周边文字和图片说明。支持可选 OCR、包含和排除关键词、宽度筛选及相同预览分组。
- **交付**。候选清单可以导出为中英文 HTML，支持检索、筛选、收藏和导出。自动检索只给线索，实际采用前还需打开原始材料，核对参赛规则、授权和证据边界。

## 安装和快速体验

保留 Antigravity 使用的 `SKILL.md`，附 Codex 界面元数据。将整个仓库放入你的 Agent 支持的技能目录。下例使用项目级路径。已有克隆在确认本地改动后可用 `git pull --ff-only` 更新。Python 工具建议使用 3.10 以上版本和独立虚拟环境。

```bash
git clone https://github.com/2011185725jk-ctrl/write-competition-application.git .agents/skills/write-competition-application
cd .agents/skills/write-competition-application
python -m pip install -r requirements.txt
```

**离线体验**。在仓库根目录生成可搜索的赛事目录，用浏览器打开 `dist/library.html`。收藏仅保留在当前页面，关闭前导出。

```bash
python scripts/competition_sources.py --out dist/events.json
python scripts/collect_materials.py --include dist/events.json --out dist/library.json --html dist/library.html
```

**联网搜集**。只发送明确给出的公开关键词。使用不同语言可重复指定 `--public-query`。不要把未公开的项目名、代码、个人信息或私有链接作为关键词。网络、地区和服务限流会影响结果，失败和零命中分别记录。

```bash
python scripts/collect_materials.py --providers crossref datacite github archive openverse commons nasa --public-query "urban heat island" --limit 5 --out dist/heat.json --html dist/heat.html
```

**检查提交文件**。按当届要求填写清单，参见[非 Word 检查示例](references/entry-checks.md)。支持 CSV 表头、记录数和 ID 集合，ZIP 成员，图片像素，文本词数和字符数，文件字节数及带 UTC 偏移的截止时间。内容、资格、署名和平台是否接受仍需复核。

## 中文申报书与立体图文

用[评审改稿示范](references/jury-review.md)把评分项落实到正文与证据。填写[官方 Word 模板](references/docx-workflow.md)或生成自主版式。图像先按[识图流程](references/visual-research.md)复核。图中是虚构教学示例。文字和表格可编辑，分层示意图由 [JSON](examples/depth-demo.json) 重绘。

<details>
<summary>查看读码工位的立体分解图示例与生成命令</summary>

<p align="center"><img src="examples/depth-demo.png" alt="读码工位的分层轴测图和测试对照表" width="620"></p>

```bash
python scripts/build_docx.py examples/depth-demo.json dist/demo.docx
python scripts/render_pdf_preview.py dist/demo.docx --pdf dist/demo.pdf --pages-dir dist/pages
```

导出 PDF 需 LibreOffice 或 Windows Word。中文图表需要可用的中文字体。按[工作区与验收记录](references/workspace.md)区分自动检查、人工核验和逐页审阅。
</details>

## 参与维护

新增比赛时在[目录](references/competition-sources.json)中提供原名、常用别名、地区、类型、检索语言及主办方的直接链接。不要写死当前截止日或默认资格。提交前运行离线测试。请勿提交个人材料、未公开作品、源文件索引、下载的往届作品或评审记录。打包内容不含测试目录。

```bash
python -m unittest discover -s tests -v
python scripts/pack_skill.py . --out dist/write-competition-application.skill
```

[全球赛制指南](references/global-playbook.md) · [MIT License](LICENSE)
