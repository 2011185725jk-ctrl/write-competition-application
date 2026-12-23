---
name: write-competition-application
description: >-
  检索并核验大学生竞赛的当届规则、通知、评分标准和官方申报书模板，调研往届公开优秀作品与获奖案例，
  整理本地多版本材料并建立去重标杆库，基于项目证据撰写、填充、从零排版和审查申报书、项目计划书、
  作品说明书、政策符合性配套材料（响应表/原创与 AI 使用承诺书/推荐汇总表字段/佐证目录/网报短文本）与竞赛汇报材料，
  输出规范 DOCX、PDF 预览、排版与文件体积审计、数字一致性检查及合规报告。
  适用于中国国际大学生创新大赛（原“互联网+”）、挑战杯（“大挑”与“小挑”）及其他大学生创新创业、学术科技、项目路演类比赛；
  当用户提到赛事申报书、项目计划书、官方模板填写、政策符合性材料、承诺书/推荐表/佐证目录、往届优秀作品参考、
  排版优化或申报书润色审查时激活。
---

# 竞赛申报书研究、撰写与排版

## 核心原则

- 先锁定**赛事全称、年份/届次、赛道组别、校/省/国赛阶段和报送单位**，再查规则。不同年份、组别和层级的模板不可混用。
- 当届官方通知和原始附件优先。用户所在学校的通知决定本校报送方式、截止时间、名额和附加材料；国家、省、校要求按适用范围合并，冲突时列出证据并请用户向赛事组织方确认，不擅自取舍。
- 往届优秀申报书全文经常不公开。严格区分 **A 公开全文 / B 官方项目库 / C 公开路演或答辩材料 / D 获奖名单与新闻 / E 来源不明转载**；找不到全文就明说，绝不把摘要或拼凑文本冒充获奖作品全文。用户提供的“终版/获奖作品”仍须核验来源与奖项，既可提炼优点，也要主动查错。
- 写作遵循“事实—证据—表达”。不虚构营收、融资、订单、用户量、专利授权、检测报告、论文、获奖、政策数据、访谈或参考文献。未知项与待补证明**优先集中在内部工作文件**（`evidence-ledger.json` 与 `待补事实与材料清单.md`）中管理；正式申报书正文保持自然、专业、流畅的参赛团队口吻，**不夹带“本文件由 AI/Skill 生成”“作为 AI”“仅供参考”等工具自指或免责性描述**。
- 强化视觉排版与程序图表（**去 AI 模板味**）：读取 [references/visual-design-system.md](references/visual-design-system.md)。遵循 **60-30-10 中性纸墨配色**与**视内容特征选图或打表**原则——问卷痛点优先用 `horizontal_bar_notes`、竞品定位用 `quadrant_matrix`、风险评估用 `risk_heatmap`、推进流程用 `process_flow`、架构用 `architecture_layers`、多方协同用 `ecosystem_cycle`、规划用 `roadmap_gantt`；表格按场景混搭 `three_line`（三线表）/ `editorial_minimal` / `financial_ledger`（双底线账表）/ `matrix_badge` / `accent_header`（全篇克制 `<= 25%`），严禁全篇套用同一种实心绿/蓝表头和浅底边框盒。
- 多版本材料先指定唯一基准稿。版本号最大、文件最大或名称含“最终版”都不必然是最新最佳版本；合稿时防止旧数字和已删除内容回流。
- 官方模板优先于美观。有官方 `.docx` 模板时保留字段、表序、页面设置和必填说明，不擅自增删官方章节；无官方模板时再使用排版生成脚本输出规范文档。
- 不上传未公开项目资料到外部网站。网络搜索只使用赛事和公开行业关键词，不把未公开技术秘密、个人信息或财务明细写进搜索词。

## 工作流

### 1. 明确任务与建立工作区

先从用户消息和附件提取已知信息，只追问会改变规则检索或交付物的关键缺项：赛事准确名称、年份/届次、校赛/省赛/国赛、赛道/组别、学校（如适用）、截止时间、是否盲审、已有材料和目标交付物。用户希望直接开始或要求制作示例时，带着明确假设推进，并在报告首页列出假设。

若用户还要求路演 PPT、讲稿或答辩题库，可在申报书稳定后派生，先保证申报书与官方规则及核心数字口径一致。

初始化工作区（`<skill-dir>` 为本 `SKILL.md` 所在目录，所有产物放在用户工作区而非 Skill 目录）：

```bash
python <skill-dir>/scripts/init_workspace.py <项目工作区> --competition "赛事全称" --edition "年份或届次" --stage "校赛/省赛/国赛" --track "赛道"
```

脚本只创建缺失文件，不覆盖已有内容。将用户提供的计划书、论文、专利、合同、财务表、调研数据、图片、旧申报书复制到 `03_materials/`；修改外部文件前先复制到工作区。

### 2. 盘点项目材料与事实台账

读取用户材料时，使用环境中可用的文档/表格/PDF 解析工具或 Python 库（如 `python-docx`、`pymupdf`/`pypdf`、`openpyxl`）。材料较多或含多个版本时，读取 [references/material-learning-and-blueprints.md](references/material-learning-and-blueprints.md)，先建立本地索引并去重：

```bash
python <skill-dir>/scripts/ingest_materials.py <材料目录或文件...> --out <项目工作区>/02_benchmarks/library --recursive
```

若材料同时包含本项目历史稿和外部参考作品，分别建立 `03_materials/index/` 与 `02_benchmarks/library/`，避免角色混淆。根据索引选择用户确认的最新完整基准稿，并保留财务、图表等专项版本用于核对。扫描版或文字层残缺的 PDF 先 OCR，不根据不完整提取文本总结全文。

形成：

- `project-brief.json`：赛事身份、项目身份、限制条件、禁用词（盲审学校名/人名/学院/导师/基地等）、官方模板路径。
- `evidence-ledger.json`：每条关键事实一个稳定 ID，记录表述、数值/单位、时间口径、状态、证据文件或 URL。
- 证据缺口清单：区分“用户自述但未附证明”“外部已核验”“估算/预测”“缺失”。预测值必须标假设、模型和口径，不能写成已实现成绩。

事实状态只用：`verified`（有可追溯证据）、`user_provided`（用户确认但未独立核验）、`estimated`（预测或估算）、`unverified`（存疑）、`missing`（缺失）。交付前运行脚本会拦截 `missing`/`unverified`。

集中向用户提问时按重要性排序，一次不超过 8 个关键问题，并为每题说明影响哪个章节或资格项。等待回复期间可先完成规则检索、提纲和不依赖缺项的正文。

### 3. 检索当届规则、模板与往届案例

读取 [references/research-and-evidence.md](references/research-and-evidence.md)。使用联网搜索与网页读取工具（遇到需登录或动态交互页面时，请用户协助下载或使用浏览器工具）；官方附件下载到 `01_requirements/`，并实际打开验证格式与内容，不只看下载链接名称。

至少完成三张表：

1. **规则与要求矩阵**（写入 `requirements-matrix.csv`）：资格、赛道/组别、作品完成时间、申报限制、字数/页数、字体版式、匿名要求、文件命名、格式与大小、提交系统/邮箱、截止日期、签章/承诺、附件清单、AI 使用或学术诚信要求。每行记录来源 URL 与页码/章节。
2. **评分标准—章节映射**：把官方评审维度、权重或高频关注点映射到申报书章节和项目证据；官方未公布权重时明确写“未公开/未找到”，不自造官方权重。
3. **往届标杆笔记**（写入 `02_benchmarks/benchmark-notes.md`）：优先同赛事、同赛道/类别、相近层级与近三届；记录公开程度（A–E 级）、结构、论证链、证据呈现和可借鉴点。目标 3—5 个有代表性的公开案例；公开全文不足时，用公开项目库、获奖报道、答辩展示页和高校经验分享补充，并降低结论强度。不得照搬文字、数据、图表或商业机密。

在 `sources.json` 中记录所有实际使用的来源。检索摘要只是线索，关键数字尽量回溯原始政策、统计公报、论文或行业报告。

### 4. 确定提纲与篇幅预算

读取 [references/competition-guides.md](references/competition-guides.md)、[references/writing-and-fact-checking.md](references/writing-and-fact-checking.md) 与 [references/empirical-lessons-and-patterns.md](references/empirical-lessons-and-patterns.md)；需要选择文档结构或处理本地多版本案例时，同时读取 [references/material-learning-and-blueprints.md](references/material-learning-and-blueprints.md)。

同时规划**政策符合性与申报配套材料**（读取 [references/policy-compliance-and-forms.md](references/policy-compliance-and-forms.md)），在 `06_compliance/` 下建立：
- `policy-alignment.csv`：每条政策响应严格按“政策条款（发文机关+日期）→ 项目具体动作 → 可核验指标 → 证据 ID”编写，严禁贴空洞标签。
- `portal-fields.json`：按 200/500/1000 字符硬上限准备网报系统短文本，保守统计含标点字符数，核心数字与正文同源。
- 配套表单规划：原创性与 AI 使用披露承诺书（签章处留白）、学院/校级推荐汇总表字段、7 大类佐证材料目录册、行业专项合规卡。

- 有官方模板：提纲严格服从模板字段、表格和说明；提纲只作为内部写作蓝图。
- 只有官方结构说明：按说明组织章节。
- 没有当届官方模板：先找本校当届附件，再参考相邻层级当届附件，明确标为“非官方临时版/通用排版版”，不得伪装成官方模板。
- 把页数、字数、附件大小等硬约束分配到各节，给表格和图预留空间。按官方评分点安排证据密度，而不是平均分配字数。
- 在 `section-blueprint.csv` 中逐节登记官方要求、核心论点、证据 ID、指标 ID、当前/计划状态和篇幅预算；没有证据的章节不得靠扩写套话填满。

### 5. 撰写与交叉核对

先写证据最充分的章节，再写摘要和执行概要，保证摘要、正文、财务表、图表和 PPT 口径一致。每节采用“结论—机制—证据—边界与赛事价值”，删除空泛排比和换项目也成立的套话。

写作中引用事实台账 ID 做内部核对，最终正式稿按赛事要求决定是否保留脚注/参考文献。引用外部数据必须给来源与年份；政策、市场和竞品数据标明统计口径。涉及技术效果时写清实验条件、对照基线、样本量和指标定义。商业预测与历史实绩分开呈现。

在 `metric-register.csv` 中统一通道数、容量、精度、样本量、售价、成本、营收、融资等关键指标，区分设计值/实测值、原型/量产、历史/预测。完成草稿后提取数字陈述并逐项复核：

```bash
python <skill-dir>/scripts/extract_numeric_claims.py <草稿.docx> --out <项目工作区>/04_drafts/numeric-claims.csv
```

重点核对摘要、参数表、正文、图注、财务表和 PPT；发现冲突时回到原始证据裁决，不按版本多数或“看起来合理”自行选值。

盲审版本同时在正文、页眉页脚、图表、SmartArt、媒体文件名、文件属性和 PDF 正文/元数据中排查学校、学院、团队成员、指导教师等身份信息；不确定时输出实名版与盲审版两套，并标明用途。

### 6. 填充或生成排版 DOCX

读取 [references/docx-workflow.md](references/docx-workflow.md)，按是否有官方 `.docx` 模板分两条路径执行：

#### 路径 A：有官方 `.docx` 模板（优先）

1. 用官方原始 `.docx` 作为底稿；`.doc` 先用 LibreOffice 或 Microsoft Word 转换为 `.docx` 并核对转换前后的表格与分页。
2. 运行模板检查：

   ```bash
   python <skill-dir>/scripts/inspect_docx.py <官方模板.docx> --out template-inspection.json --text-out template-text.txt --include-empty
   ```

3. 把字段值写入 `content-map.json`（`replacements` 替换 `{{字段名}}`；`paragraphs` 按定位符替换整段文本，支持 `\n` 自动转 `<w:br/>`）。定位符只在**同一未修改模板**上有效。
4. 填充到新文件，绝不覆盖官方原件：

   ```bash
   python <skill-dir>/scripts/fill_docx.py <官方模板.docx> <输出.docx> --mapping content-map.json
   ```

   合并单元格、内容控件、复选框或复杂多段新增超出脚本能力时，使用 OOXML/`python-docx` 在副本上精准编辑。

#### 路径 B：无官方模板（项目计划书 / 自主排版申报书 / 政策配套材料包）

1. 需要配套数据图、技术架构图或财务趋势图时，先用 `matplotlib` 等生成高分辨率 PNG（配色与文档主题一致，中文字体清晰）。
2. 按 [references/docx-workflow.md](references/docx-workflow.md) 编写 `build-spec.json`（v3.0 支持 `modern_clean` / `gb_official` 字体预设、安全边距钳制、Pillow 大图自动压缩、`signature_block` 空白签章栏、`checklist` 合规自查表、`field_box` 含实时字符校验的网报速填框及 `eco_teal` / `academic_blue` / `innovation_red` 配色）。
3. 生成申报书及可选的配套材料包 DOCX：

   ```bash
   python <skill-dir>/scripts/build_docx.py <build-spec.json> <输出.docx>
   ```

### 7. 排版深度审计、合规检查与视觉验收

先运行**基于真实参赛语料库缺陷固化的排版与体积审计**（检测 >20 MB 上传超限、过窄打印边距 `<1.2cm`、字体大杂烩、表格缺失 `tblHeader`/`cantSplit`、标题缺 `keepNext`、编号跳号与重复、手工过期目录及文档属性残留）：

```bash
python <skill-dir>/scripts/audit_docx_layout.py <输出.docx> --max-mb 20 --out 04_drafts/layout-audit.json
```

再使用跨平台预览脚本导出 PDF 并逐页渲染为 PNG（自动优先调用 LibreOffice，Windows 下回退 Microsoft Word COM，并用 `pymupdf` 切分页面图）：

```bash
python <skill-dir>/scripts/render_pdf_preview.py <输出.docx> --pdf <渲染稿.pdf> --pages-dir <页面预览目录>
```

再运行合规检查脚本（同时检查占位符、待补标记、字数/页数/体积、标题连续性、匿名泄露含图表/媒体文件名/PDF 正文、文档属性元数据、AI 腔与夸大词提示、事实台账、强制规则矩阵及政策符合性表绑定情况）：

```bash
python <skill-dir>/scripts/validate_application.py <输出.docx> --brief project-brief.json --ledger evidence-ledger.json --requirements requirements-matrix.csv --policy-alignment 06_compliance/policy-alignment.csv --pdf <渲染稿.pdf> --max-mb 20 --report validation-report.json
```

逐页查看渲染图（页数多时分批，不可只看首页），重点检查：表格跨页与截断、文字溢出、图片清晰度、孤立标题、空白页、目录页码、字体替换、页眉页脚、签章位置。

只有实际完成逐页检查后，才在最终复检命令末尾添加 `--visual-review passed`。没有渲染工具或没有逐页查看时保持默认 `pending`，明确写“未完成渲染级分页验收”，不能声称版式已验收或输出为可提交终稿。

## 交付契约

默认在 `05_output/` 提供：

- 可编辑的申报书 `.docx`（有官方模板时以其命名和结构为准）。
- 政策符合性与申报配套材料包 `.docx`（及预览 `.pdf`：含政策符合性响应表、原创与 AI 使用披露承诺书留白签章页、团队资格核验表、7 大类佐证目录册、网报短文本速填框及行业专项自查卡）。
- 渲染预览 `.pdf` 及页面检查状态（环境允许时）。
- `提交前检查清单.md`：规则矩阵完成度、篇幅/匿名/体积检查、签章与附件、提交入口和截止时间、文件命名。
- `待补事实与材料清单.md`：每个待补项对应章节、影响、建议证据、责任人或需用户回答的问题。
- `来源与往届参考说明.md`：实际引用来源、检索日期、官方模板版本，以及往届案例公开程度和借鉴边界。
- `指标与数字一致性表.csv`：关键参数、财务数字和跨章节复核结果。
- `validation-report.json` 与 `layout-audit.json`：区分自动检查 `passed` 与可提交状态 `submission_ready`。

最终回复简要报告：所用规则版本、基准稿与标杆选择、输出文件链接、硬性检查是否通过、仍待补的关键事实、风格提示及视觉验收状态。只有所有强制要求满足且渲染检查通过时才称“可提交终稿”。
