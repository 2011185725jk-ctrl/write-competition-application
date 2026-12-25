# 竞赛申报书写作与评审

**write-competition-application · v6.0**　适用于中国国际大学生创新大赛、挑战杯和其他大学生创新创业、学术科技竞赛的 Agent Skill。

从一段限字摘要到整本申报书，都可以按任务范围使用。它会围绕当届评分表查材料，找出评委可能质疑的句子，给出能由原始记录支持的改写。找图时，先核对团队实拍、测试图和证明文件，再按需查公开背景素材。

## 看一个改稿例子

> 原稿写“效率提升 50%，拿到三家订单”。材料只有同批 120 件包裹的两次测试和三份试用意向函。

一次用 18 分钟，一次用 12 分钟。按处理速度算增长 50%，按用时算减少约 33.3%。只测一轮又没有误分数，不能据此断言稳定提效。意向函只能证明试用意向。参见[评分表与改稿全过程](references/jury-review.md)。

下图是**虚构教学示例**。分层图解释结构，二维表保留可复核的数字。Word 的正文、标题、表格和图题均可编辑。示意图由 [JSON 参数](examples/depth-demo.json)重绘。

<p align="center"><img src="examples/depth-demo.png" alt="读码工位的分层轴测图和测试对照表" width="640"></p>

## 可以直接这样提问

| 任务 | 发给 Agent 的请求 |
|---|---|
| 评审改稿 | 对照附件里的本届评分表，先列资格风险，再挑出最可能被追问的三句话。保留能核实的数字，给我替换段落和附件页码。 |
| 找图和识图 | 在指定文件夹、旧计划书和检测报告里找能说明原型迭代的图。先给我带编号的候选总览，说明选择理由和盲审风险。 |
| 立体排版 | 把有依据的结构画成轴测分解示意图，两版实拍等高并排。数据保留原刻度。给可编辑 Word 和 PDF，逐页看有没有跨页、模糊或遮挡。 |
| 匿名网报 | 只改项目简介，含标点不超过 200 个字符。核对试用和订单、专利申请和授权，给可粘贴版本。 |

## 安装与试用

把整个仓库作为一个技能目录安装。已有同名副本时，在原仓库确认本地修改后用 `git pull --ff-only` 更新。下面以支持项目级 `.agents/skills` 的环境为例，其他环境请换成其技能目录。仓库保留 Antigravity 兼容的 `SKILL.md` 并提供 Codex 界面元数据。

```bash
git clone https://github.com/2011185725jk-ctrl/write-competition-application.git .agents/skills/write-competition-application
cd .agents/skills/write-competition-application
python -m pip install -r requirements.txt
python scripts/build_docx.py examples/depth-demo.json dist/demo.docx
python scripts/render_pdf_preview.py dist/demo.docx --pdf dist/demo.pdf --pages-dir dist/pages
```

推荐 Python 3.10+，使用独立虚拟环境。导出 PDF 需要 LibreOffice 或 Windows Word。中文图表需要可用的中文字体，如微软雅黑或 Noto Sans CJK SC。仅使用文字指导时不必运行脚本。

## 从材料里找图

以下命令从技能目录运行，`../materials` 请换成项目材料目录。输出目录仅存本地，避免与 Git 仓库或同步盘混用。

```bash
python scripts/visual_library.py ../materials --out ../private-visuals
python scripts/visual_library.py --out ../private-visuals --query 灯条 读码 反光
python scripts/find_public_images.py --public-query "parcel sorting conveyor" --out ../public-images.json
```

- **本地**　独立图片、Word 和演示文件内嵌图、PDF 页面和位图按字节去重，保留出现位置。看 `visuals.json` 和总览图。检索使用图注附近文字、文件名、OCR 和看图后补充的标签。无文字照片要实际打开看。
- **可选 OCR**　建库命令追加 `--ocr windows --lang zh-Hans-CN`，或在已安装 Tesseract 与语言包的环境追加 `--ocr tesseract --lang chi_sim+eng`。识别会漏读，不能代替原件核验。
- **联网**　第三条命令将公开搜索词发送到 Openverse，追加 `--provider commons` 可改查 Wikimedia Commons。仅返回候选原页、尺寸和许可线索，不自动下载。公开配图不能证明团队实际做过项目。详见[素材检索与识图](references/visual-research.md)。

## 全稿工作流

1. [入口与任务选择](SKILL.md) · [赛事差异](references/competition-guides.md) · [通知、附件与往届作品](references/research-and-evidence.md)
2. [多稿去重与版本选择](references/material-learning-and-blueprints.md) · [证据和计算口径](references/writing-and-fact-checking.md) · [配套表单](references/policy-compliance-and-forms.md)
3. [官方模板与自主排版](references/docx-workflow.md) · [立体分解和对照图](references/visual-design-system.md) · [本地工作区与终稿检查](references/workspace.md)

**升级提示**　原来的草稿检查命令仍可运行。`passed` 只代表本次自动检查结果。要得到 `submission_ready`，还需填写工作区记录，完成本版内容、数字、规则和逐页视觉复核。换稿后原复核不会沿用。脚本不核定参赛资格、事实真伪或获奖概率。不得代签、伪造实绩或隐瞒应披露的 AI 使用情况。

## 测试和打包

```bash
python -m unittest discover -s tests -v
python scripts/pack_skill.py . --out dist/write-competition-application.skill
```

测试使用临时合成材料，不请求外部服务。打包前仅保留可公开的示例。请勿把真实参赛材料、合同、财务表、校名、个人信息、受保护的往届全文、图片索引或内部检查报告提交到仓库。

[版本记录](CHANGELOG.md) · [MIT License](LICENSE)
