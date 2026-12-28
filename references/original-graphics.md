# 用自己的项目画图

[看三页成稿和原图](https://2011185725jk-ctrl.github.io/write-competition-application/figures/) · [工程稿输入](../examples/illustrated-job.json) · [配图与下载流程](auto-production.md)

把原稿交给助手时，可以这样说。

> 这是允许自由排版的工程项目书。保留我的图、数字和原意。切开背垫画出层序，画一张上下压板夹住试样的布置图，把三种芯材在相同位移下的力放在一起比较。请把图排回第一次讲到它的段落。给我可编辑 Word、逐页预览和能单独重画的图。没有说明的仪器和数据不要补。

先核实当届规则。别把往届作品、论文插图、专利附图、品牌外形或网络图片当成本项目的绘图素材。只用团队有权使用的文字、参数与数据。项目涉及保密、合作或未公开设计时，先确认允许展示的范围。下列绘图过程在本地运行，不请求图片服务，不随文件分发字体。示例均为虚构，不能用来证明任何团队的成果。

## 1　先用一段话试排

把这些句子存成 UTF-8 的 `项目.md`。也可用纯文本。井号用于分节，每个非空行算一段。

```markdown
# 我们打算怎样比较背垫

## 层序

复合板从上到下依次为保护膜（0.5 mm）、泡棉芯层（4 mm）和铝板（1 mm）。

## 测试安排

压缩试验中，试样放在上压板和下压板之间，力传感器位于上压板上方。

## 模拟读数

| 试样 | 平均力（N） |
| --- | ---: |
| 甲 | 38 |
| 乙 | 25 |
| 丙 | 32 |
```

在已配置[项目依赖](commands.md)的 Skill 根目录运行。每次选一个新文件夹。

```bash
python scripts/prepare_submission.py 项目.md --out ../图文稿
python scripts/prepare_submission.py examples/illustrated-job.json --offline --out ../工程样张
```

点开 `index.html` 先看图和去留说明，再读 `draft.docx` 与 `draft.pdf`。正文、表格和图注可在 Word 编辑。图内标注随 `figures/` 中的 JSON 重绘，PNG 宽 2400 像素。`illustrated.json` 保留排版参数。`manifest.json` 的 `generated_visuals` 记录正文位置、模型、来源类别、文件校验值和是否排入。与下载的原件分开存放。

导出 PDF 需要 LibreOffice 或 Windows 版 Word，并安装支持相应文字的字体。没有转换器时可用 `--no-pdf`，此时没有实页预览，不能认定页数已通过检查。`--style mono` 生成单色稿。原有实拍图保持原件，单独核对彩色证据能否黑白打印。

## 2　已有 Word 时先保护原稿

```bash
python scripts/illustrate_docx.py 项目.docx --out ../独立配图
python scripts/illustrate_docx.py 项目.docx --free-layout --out ../带图副本
```

第一条只出图包。第二条仅适用于作者已允许自由排版的单节、单栏稿件，另存带图副本。原稿保留，已有图的小节不会再插图。程序读普通正文、标题 1–3 和简单数据表。页眉、批注、修订和隐藏内容不能用来补事实。受保护文件、内容控件、签名、修订、批注和复杂对象可能被拒绝。原件上限 25 MB。副本保留原稿属性和原有外部链接，**不会替你匿名或脱敏**。公开或送审前另做核对。已有多栏稿可只取图包。固定报名表走[模板填报](docx-workflow.md)。

可加 `--rules 规则.json`，文件直接写下文的规则对象。原稿未获准改动或不确定是否允许插图时，保持原件。不要把找来的获奖原稿交给这个命令。

## 3　说明哪些事实，能画什么

| 图种 | 需要原稿给出的信息 | 可以看哪个例子 |
| --- | --- | --- |
| 技术剖面 | 板、垫或管，2 至 6 层的明确顺序。给出层厚时标到对应层旁，几何厚度仅为示意 | [英文管壁试验](../examples/pipe-trial.md) |
| 设备效果图 | 检测仪与显示屏、工业相机与镜头和机身，或相机在输送带上方。按原文选用探头、按钮、底座、包裹和补光 | [检测仪](../examples/illustrated-job.json) |
| 实验场景 | 试样和上下压板、三点弯曲的支点、落锤与支承台，或两个容器和测温探头的对照布置 | [双杯测温](../examples/field-notes.md) |
| 工作流程 | 用箭头明确列出的 3 至 5 个短步骤。按记录、计时、计算、复核等动作绘制图标 | [窗口调研](../examples/queue-study.md) |
| 数值比较 | 同单位、同口径的 2 至 7 组读数，支持正数、负数、零与百分比。前后两列标题须指向同一指标和单位 | [营业测算](../examples/daily-cost.md) |

程序识别部分中英文句式，不理解所有自由描述。核对术语和顺序，按需由助手把**已知事实**写成参数。未经确认的部件、第三方凭证、真实样机和实拍要求要留待作者处理。几何模型的颜色、倒角、光源、支承和相对尺寸是绘图选择，不能当作加工图、仿真计算结果或实物照片。信息图保留二维共用刻度，空白、区间、合计、不同单位和不可比的数据不自动画在一起。程序不参与计算平均值或推断因果。

## 4　配置项目自己的图

工程任务用 [JSON 示例](../examples/illustrated-job.json)。在 `project.blocks` 的段落或表格上放 `visual` 可指定图。正文和图题要能相互解释。`visual_caption` 用于原生图注，不写图号。

```json
{
  "type": "paragraph",
  "text": "检测相机位于输送带上方，两侧补光，读取包裹顶部的条码。",
  "visual": {
    "kind": "equipment",
    "model": "conveyor",
    "title": "包裹到达读码工位时的位置",
    "lights": true, "parcel": true, "barcode": true
  },
  "visual_caption": "俯视相机面向标签所在的顶面。支架外形仅作示意。"
}
```

- `cutaway` 支持 `laminate` 和 `tube`。`layers` 从上至下或从外至内，元素为名称或 `{"name":"泡棉","detail":"4 mm","color":"#D48C42"}`。
- `equipment` 支持 `instrument`（`probe`、`buttons`）、`camera`（`mount`）、`conveyor`（上例）。
- `experiment` 支持 `compression`、`bending`、`impact`、`thermal`。按已知条件填写 `sample`、`load_cell`、`round_sample` 或双杯的 `groups`、`jacket`、`water`。保温套位于右侧，若与原文冲突则不要使用。
- `infographic` 可用 `sequence` 和 `steps`。`comparison` 填 `labels`、`values` 与 `unit`。`paired` 再给 `second` 和 `groups`。模拟数据显式写 `"illustrative": true`，条件写 `basis`。多列表需在表格块指定从 0 起算的 `chart_column`，第 0 列是分组，`chart_basis` 写条件。无法比较时设 `"comparable": false`。
- 中英文图面用 `language` 选择 `zh` 或 `en`。图的交付标识留在图内。文字太长或零件被遮挡会要求改图，避免图上贴错标注。

### 自定义装配与重绘

[套筒支座的完整参数](../examples/section-bearing.json)展示同轴部件和切口。支持前三类图的 `assembly` 模型。2 至 60 个部件，给 1 至 6 个关键部件填 `name`。`view` 为绕竖轴的方位角与仰角，单位为度。零度方位从负 Y 方向观察，正角向正 X 转。

- `box` 的 `at` 是底面中心，`size` 是长、宽、高。`angle` 绕竖轴旋转，`radius` 表示圆角。`notch` 给出局部平面内的两个坐标，切掉正 X、负 Y 一角，不能与圆角同用。
- `post` 的 `at` 是起始端中心，`size` 为半径和长度。`axis` 取 0、1、2，分别沿正 X、Y、Z。`bore` 是内孔半径，`cut` 可切去四分之一。手工剖面至少有一个切口。
- 坐标采用统一相对单位。可选 `color` 和 `finish`，如 `metal`、`alloy`、`matte`、`foam`、`weave`。不从外部载入纹理、标识、字体文件或模型。请核对各件是否相接、是否干涉、剖切方向和名称是否正确。

```bash
python scripts/generate_diagrams.py examples/section-bearing.json ../支座.png
python scripts/generate_diagrams.py ../工程样张/figures/02-cutaway.json ../另一版剖面.png
```

改图后把参数写回任务文件，重新生成整稿，复核图注与上下文。已导出的 Word 不会随 JSON 自动更新。

## 5　决定哪些图进入正文

- 手工图位、已核实的项目配图优先，随后是项目自绘图，最后考虑授权背景图。已占用的段落区间不重复填图。`layout.max_figures` 默认最多增加 6 张，每个小节至多自动加 1 张。`layout.exclude` 可列排除词。在对应块写 `"illustrate": false`，或只禁自动绘制用 `"visual": false`。`--no-auto-visuals` 保留手动图和已有配图流程。
- 在 `learning.rules` 写入当届明确要求，例如 `{"max_figures":4,"max_pages":6,"min_ppi":300}`。禁止生成图用 `allow_generated: false`，禁止配图用 `allow_images: false`，仅平面图用 `allow_depth: false`。已有冲突的手工绘图指令先修正再排。`locked_layout: true` 保留正式模板流程。使用原件和人工指定图位时仍需按规则检查。
- 开启 PDF 预览时，用真实渲染页检查页数。遇到页数超限或短末页，先试着收窄较大的自动插图。超过限制再尝试移出可选示意，原图文件保留。重复流程图挤出短末页时，仅在实排确实减少页数后才移到备选。可用 `layout.tidy_pages: false` 关闭短末页调整。指定图、文字、数据和页边距不为凑页数而删除或缩小。仍有超限时报告未通过。
- 逐页检查图题是否跟图同页，原文、图、单位和数量能否对上，是否出现读者可能误认成实证的图。图内标注用原始项目名称与数值，引用数据另在正文列出处。按当届要求披露使用的工具和生成范围，保留日期、来源与许可记录。
