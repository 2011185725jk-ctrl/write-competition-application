# 竞赛助手

**[在线查作品 ↗](https://2011185725jk-ctrl.github.io/write-competition-application/)**　 [安装](#安装)　 [案例库](references/case-library.md)　 [English](README.en.md)

查获奖作品，下载答辩 PPT 和官方模板。安装 Skill 后还能给项目书配图，排成 Word。

<a href="https://2011185725jk-ctrl.github.io/write-competition-application/#defense">
  <picture>
    <source media="(max-width: 560px)" srcset="assets/search-mobile.png">
    <img src="assets/search-preview.png" width="100%" alt="搜索算子优化，查看北京邮电大学挑战杯一等奖团队公开的决赛 PPT">
  </picture>
</a>

## 最近收进来的几份作品

**[北邮的 27 页答辩 PPT](https://2011185725jk-ctrl.github.io/write-competition-application/#defense) · 挑战杯揭榜挂帅一等奖**

建议先把 PPT 第 5 页和技术文档第 11 页并排打开。两页讲的是同一套架构，正好能看出团队上台时省掉了哪些细节。想看他们怎么证明模型跑得更快，再翻到 PPT 第 16–19 页。

[团队仓库](https://github.com/dinosaur666/Challenge-Cup-2025) · [华为赛题终审名单，搜 515501](https://developer.huaweicloud.com/tags/200035/post_2)

**[《夏小满》的路演稿](https://2011185725jk-ctrl.github.io/write-competition-application/#museum) · 第七届互联网+金奖**

团队讲完和敦煌文创的合作，接着就拆开了收入来源。设计费、销售分成、版税，分别由谁付钱，读这几段就明白了。[学校公开的讲稿](https://cxcyxy.gdjdxy.edu.cn/info/1042/1460.htm)有删节，库里收了六段。

**[《慧眼识瑕》的答辩讲稿](https://2011185725jk-ctrl.github.io/write-competition-application/#pcb) · 挑战杯揭榜挂帅特等奖**

华中科技大学的队员把讲稿写在了 [GitHub](https://github.com/HUSTMiracle/BLBDGCD_huawei2024) 上，还告诉读者哪些话是上台讲的。可以顺着开头的四个质检难点，往下找每个问题是怎么解决的。

也可以直接查 [爬壁机器人](https://2011185725jk-ctrl.github.io/write-competition-application/#robot)、[城市热岛](https://2011185725jk-ctrl.github.io/write-competition-application/#heat) 或 [CFA 财务分析](https://2011185725jk-ctrl.github.io/write-competition-application/#finance)。

## 安装

只想翻作品，用[网页版](https://2011185725jk-ctrl.github.io/write-competition-application/)就够了。想把文件存到电脑里，复制下面这段给 Codex 或 Antigravity，把最后一行换成自己的项目。

```text
请安装这个 Skill 和依赖，在我的项目目录建一个本地案例库。
https://github.com/2011185725jk-ctrl/write-competition-application

我要参加挑战杯，做电路板缺陷检测。帮我下载同类国奖作品，找出最值得看的几页。
```

<details>
<summary>命令行安装和手动下载</summary>

用 [Skills CLI](https://github.com/vercel-labs/skills) 安装需要 Node.js。

```bash
npx skills add 2011185725jk-ctrl/write-competition-application
```

然后在技能目录用 Python 3.10 或更高版本运行 `python -m pip install -r requirements.txt`。也可直接[下载 ZIP](https://github.com/2011185725jk-ctrl/write-competition-application/archive/refs/heads/main.zip)，按[手动安装说明](references/commands.md)操作。

</details>

## 手头已经有一份初稿

把比赛通知、项目书和原图放进同一个文件夹，告诉助手你要改什么。例如下面这两件事可以分开做。

> 按今年的评分表读一遍第三章。哪些地方只说了效果好，却没给对照数据？把原句和缺的证据列在一起。

> 用我拍的三张样机照片说明结构。背景图可以去找高清原图，注明出处。按官网的申报书模板排好，给我能改的 Word。

<details>
<summary>看一页排好的 Word，含零件分解图和对照表</summary>

<p align="center"><img src="examples/engineering-preview.png" width="610" alt="读码工位的分层结构、图注与测试表，数据为教学示例"></p>

这里用的是教学数据。导出 PDF 需要 LibreOffice 或 Windows 版 Word。[复现示例](references/commands.md)

</details>

## 案例库里有什么

网页可以搜 **96 条公开资料**。本地建库还会从挑战杯和国创赛名单中提取 **9,183 条项目线索**，方便按学校和题目继续找。两边都可能有同一项目的不同材料。

| 资料 | 这次实际找到的内容 |
| --- | --- |
| 完整作品 | 21 份，包括数模论文、科学写作和商业研究报告 |
| 答辩演示 | 北邮的 1 份 PPTX、CFA 全球冠军的 10 份演示 PDF |
| 讲稿和技术文档 | 华科的 1 份讲稿、北邮的 36 页技术正文节选 |
| 项目介绍 | 62 条展示和报道，包括《夏小满》的路演摘录 |

**挑战杯和国创赛的完整获奖申报书、商业计划书还在找。** 如果你是参赛队员，或见过学校、团队公开的原稿，欢迎[推荐作品](https://github.com/2011185725jk-ctrl/write-competition-application/issues/new?template=share-case.yml)。贴公开网址就好，请别把报名表和私有文件传到这里。

原件下载到自己的电脑，能否下载取决于发布方。引用请注明出处，参赛前请核对当届关于原创和 AI 辅助的规定。

[全部命令](references/commands.md) · [案例来源](references/case-library.md) · [写作分析](references/award-learning.md) · [配图与排版](references/auto-production.md) · [其他国家和赛事](references/global-playbook.md) · [更新记录](CHANGELOG.md) · [MIT](LICENSE)
