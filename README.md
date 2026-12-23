# write-competition-application

面向**大学生创新创业与学术科技汇报类竞赛**的开源 AI Agent Skill，支持：

- **中国国际大学生创新大赛**（原“互联网+”）
- **“挑战杯”系列赛事**（区分“大挑”课外学术科技作品竞赛与“小挑”中国大学生创业计划竞赛）
- **其他汇报/路演/创新创业类竞赛**（三创赛、节能减排、服务外包、职业规划、校级/省级项目申报等）

它把 **规则检索 → 往届公开案例分层调研（A–E 级）→ 多版本材料去重索引 → 事实台账与指标核对 → 政策符合性与配套表单生成（响应表/承诺书/推荐表/佐证目录/网报短文本） → 官方 Word 模板填充 / 从零专业排版 DOCX → 排版缺陷与体积深度审计 → 跨平台 PDF 渲染验收 → 盲审深扫与合规报告** 固化成可复用工作流和本地 Python 工具链。

> **红线声明**：本 Skill 严禁虚构专利号、实验数据、调研样本、财务实绩、获奖证明或参考文献；找不到往届公开全文时必须如实说明公开程度，绝不拼凑冒充；盲审版本会同时扫描正文、页眉页脚、图表/SmartArt XML、媒体文件名、文档属性及导出 PDF 正文/元数据。

---

## 目录结构

```text
write-competition-application/
├── SKILL.md                         # Skill 主工作流与触发描述（通用多 Agent 规范）
├── README.md                        # 项目说明、安装与开源使用文档
├── CHANGELOG.md                     # 版本更新日志
├── LICENSE                          # MIT License
├── requirements.txt                 # 可选/推荐 Python 依赖
├── .gitignore
├── references/                      # 按需加载的深度参考手册（Progressive Disclosure）
│   ├── competition-guides.md        # 赛事区分、2026 届次变化提醒与写作框架
│   ├── research-and-evidence.md     # 规则检索、A–E 级往届案例调研与来源登记规范
│   ├── material-learning-and-blueprints.md # 本地多版本去重筛选、案例卡与蓝图
│   ├── writing-and-fact-checking.md # 评分导向写作、证据链、反套话与交叉核对
│   ├── policy-compliance-and-forms.md # 政策符合性响应、承诺书/推荐表/佐证目录/网报字数规范
│   ├── empirical-lessons-and-patterns.md # 脱敏语料库十大高频缺陷与五类结构骨架
│   ├── visual-design-system.md          # v5.0 去模板化画报风视觉系统（多语义色+图表决策+五种表型）
│   └── docx-workflow.md                 # 模板填充(fill_docx)与画报精排版(build_docx v5.0)指南
├── scripts/                         # 可直接执行的本地 Python 工具脚本
│   ├── init_workspace.py            # 初始化非破坏性项目与合规工作区
│   ├── ingest_materials.py          # 本地 DOCX/PDF/TXT/MD 材料建库与哈希去重
│   ├── inspect_docx.py              # 解析官方 DOCX 模板段落定位符与占位符
│   ├── fill_docx.py                 # 按占位符或定位符精准填充官方 DOCX（支持换行转 <w:br/>）
│   ├── build_docx.py                # 去模板化画报排版 / 合规表单包引擎（v5.0，白底封面/五种表型/内联图表）
│   ├── generate_diagrams.py         # 300-DPI 语义多色图表引擎（流程/架构/协同/甘特/柱线/条形/象限/热力图）
│   ├── audit_docx_layout.py         # 字体混排、表格单调性、保护、边距、标题跳号、目录过期与体积审计
│   ├── extract_numeric_claims.py    # 提取草稿数字陈述供口径与财务一致性复核
│   ├── render_pdf_preview.py        # 跨平台导出 PDF（LibreOffice / Word COM）并切分 PNG 预览
│   ├── validate_application.py      # 占位符、规则/政策矩阵、台账、体积、盲审深扫与 AI 腔检查
│   ├── pdf_utils.py                 # 自动兼容 pymupdf / pypdf / pdfplumber 的 PDF 工具层
│   ├── docx_xml_utils.py            # 共享 OOXML 读写与盲审审计工具
│   └── pack_skill.py                # 校验并打包为可分发的 .skill 归档文件
└── examples/                        # 脱敏 starter 配置示例
    ├── README.md
    ├── sample-content-map.json
    └── sample-build-spec.json
```

---

## 快速安装

推荐使用 Python 3.10+，并建议创建独立的虚拟环境（如 `.venv`、`conda`），避免依赖污染全局 Python 环境。

### 1. 创建并激活虚拟环境

Windows PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS / Linux:

```powershell
python3 -m venv .venv
source .venv/bin/activate
```

### 2. 安装 Python 依赖

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> 说明：`fill_docx.py` / `inspect_docx.py` 仅需 `lxml`；`build_docx.py` 需要 `python-docx`；PDF 读取自动兼容 `pymupdf`、`pypdf`、`pdfplumber` 任一库；逐页渲染 PNG 需要 `pymupdf` 及本地已安装的 **LibreOffice** 或 **Windows Microsoft Word**。

如果下载较慢或出现 SSL 连接错误，可以使用国内镜像：

```
python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3.验证安装

```
python -m pip list
```

### 4. 安装为 Agent Skill

**方式 A：Antigravity 全局 Skill（推荐，所有项目通用）**

- Windows PowerShell：
  ```powershell
  git clone https://github.com/<your-username>/write-competition-application.git "$env:USERPROFILE\.gemini\config\skills\write-competition-application"
  ```
- macOS / Linux：
  ```bash
  git clone https://github.com/<your-username>/write-competition-application.git ~/.gemini/config/skills/write-competition-application
  ```

**方式 B：Antigravity 项目级 Skill**

将仓库克隆或复制到目标项目的 `.agents/skills/write-competition-application/` 目录下。

**方式 C：其他支持 `SKILL.md` 的 Agent**

将本目录放入对应平台的全局或项目 `skills/` 目录即可（如 Claude Code 的 `~/.claude/skills/write-competition-application/`）；本 Skill 不绑定单一厂商私有工具名，可跨平台复用。

**方式 D：发布 `.skill` 单文件归档（GitHub Releases）**

```bash
python scripts/pack_skill.py . --out dist/write-competition-application.skill
```

---

## 使用示例（对话提示词）

安装完成后，直接告诉 Agent：

- “帮我用 `write-competition-application` 查一下 2026 年中国国际大学生创新大赛高教主赛道本科生创意组的规则和往届公开案例，然后根据我文件夹里的材料帮我填好本校官方 `.docx` 模板。”
- “我们要参加第十五届‘挑战杯’中国大学生创业计划竞赛生态文明建设和绿色低碳发展组别，目前没有固定 Word 模板，请帮我规划结构、排版生成一份完整申报书并做合规检查。”
- “我这里有 6 个版本的旧计划书，帮我去重索引、找出冲突数字并按评审标准输出待补事实清单。”

### 核心脚本 CLI 速查

```bash
# 1. 初始化工作区
python scripts/init_workspace.py ./my-comp-work --competition "挑战杯" --edition "第十五届/2026" --stage "校赛" --track "生态文明建设和绿色低碳发展"

# 2. 本地材料去重与索引
python scripts/ingest_materials.py ./raw_materials --out ./my-comp-work/03_materials/index --recursive

# 3A. 有官方模板：解析并填充
python scripts/inspect_docx.py template.docx --out inspect.json --text-out template.txt --include-empty
python scripts/fill_docx.py template.docx 05_output/申报书.docx --mapping content-map.json

# 3B. 无官方模板：按 JSON 规范生成专业排版 DOCX
python scripts/build_docx.py build-spec.json 05_output/申报书.docx

# 4. 提取数字陈述用于核对
python scripts/extract_numeric_claims.py 05_output/申报书.docx --out 04_drafts/numeric-claims.csv

# 5. 导出 PDF 并渲染每页 PNG 预览
python scripts/render_pdf_preview.py 05_output/申报书.docx --pdf 05_output/申报书.pdf --pages-dir 04_drafts/pages

# 6. 执行盲审深扫、台账、AI 腔、字数页数与规则矩阵验收
python scripts/validate_application.py 05_output/申报书.docx \
  --brief project-brief.json \
  --ledger evidence-ledger.json \
  --requirements requirements-matrix.csv \
  --pdf 05_output/申报书.pdf \
  --report 05_output/validation-report.json
```

---

## 开源隐私与贡献规范

- **严禁提交真实参赛材料**：不要把包含姓名、学校、联系方式、未公开技术细节、合同、财务明细或受版权保护的往届全文提交到仓库或 PR。
- 提交规则补充或脚本改进时，请先运行 `python scripts/pack_skill.py .` 校验 `SKILL.md` frontmatter 与压缩包完整性。

## License

MIT License
