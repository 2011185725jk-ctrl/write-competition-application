<p align="center"><img src="assets/cover.svg" width="100%" alt="这个选题，谁拿过国奖？以国创赛金奖项目角壁智行为例，查找爬壁机器人相关作品。"></p>

<h1 align="center">竞赛助手</h1>

<p align="center"><strong>发个项目题目，让 AI 帮你找往届获奖作品，看看哪一页最值得学。</strong></p>

<p align="center"><a href="#第一次用">上手</a> · <a href="#实际能找到什么">案例</a> · <a href="#交稿前还能帮什么忙">排版</a> · <a href="references/case-library.md">案例库</a> · <a href="README.en.md">English</a></p>

准备挑战杯、国创赛时，你可能也试过搜“金奖项目书”，翻了十几个网页，最后只找到一张获奖名单。

这个开源 Skill 会拿着**题目和学校**接着找。能下载的公开原稿存到你电脑上，只有报道的项目会标清出处。你还可以让它找本届模板、挑高清配图、排出能继续改的 Word。

## 第一次用

你需要一个能读文件、运行命令的 AI 助手，例如 Codex 或 Antigravity。把下面这段发给它，把最后两行换成自己的题目和需求。

```text
请安装这个竞赛助手和所需依赖，建好本地案例库。
https://github.com/2011185725jk-ctrl/write-competition-application

我要参加国创赛，做的是爬壁巡检机器人。
找最像的往届国奖项目，能下载的全文帮我存好。
```

已经装好？直接发比赛通知、项目书或几句想法就行。第一次联网建库会下载公开资料，之后可以在本地搜。

<details>
<summary><strong>习惯用命令行？展开安装方式</strong></summary>

已安装 Node.js 的用户，可在项目目录用 <a href="https://github.com/vercel-labs/skills">Skills CLI</a> 安装。

```bash
npx skills add 2011185725jk-ctrl/write-competition-application
```

装好后让助手在技能目录中执行 `python -m pip install -r requirements.txt`。使用 Python 3.10 或更新版本。也可以[下载 ZIP](https://github.com/2011185725jk-ctrl/write-competition-application/archive/refs/heads/main.zip) 后按[手动安装说明](references/commands.md)操作。

</details>

## 实际能找到什么

### ① 做爬壁机器人，怎么写创新点？

搜“爬壁机器人、壁面过渡、工业巡检”，排在第一的是北京科技大学的 **《角壁智行》**，2025 年中国国际大学生创新大赛金奖。[学校项目介绍](https://me.ustb.edu.cn/xwdt/877e52b983404126a6732c95cf2d9bb5.htm) · [获奖名单](https://www.moe.gov.cn/srcsite/A08/s7056/202602/W020260227619308665503.pdf)

这份介绍里最值得借鉴的是一个瞬间。**机器人翻过墙角时，吸附力突然变小，怎么办？**

回到自己的项目，试着把“我们优化了结构”换成一张连续照片。拍下转角前、转角中、转角后，再把同一负载下改进前后的测试结果放在旁边。评委看得见难点，也知道该看哪组数据。

这里找到的是学校介绍和获奖记录。没有公开原稿，就不会猜它的目录或版式。

<details>
<summary><strong>看看在案例库里能搜到什么</strong></summary>

![案例库搜索北京科技大学爬壁机器人，显示国创赛金奖项目及公开介绍](examples/case-search.png)

</details>

### ② 做城市热岛研究，想看完整论文

同一轮检索找到了杭州师范大学的[挑战杯特等奖项目](https://www.hznu.edu.cn/c/2023-10-31/2891267.shtml)，还下载了 [M3 Challenge 的 3 篇获奖论文](https://m3challenge.siam.org/resources/archives/2025-year-at-a-glance/2025-winning-solutions/)。前者看选题，后者可以翻到原页，比较模型、图表和验证方法。

**想自己试？** 安装后发这句就行。

```text
跑一遍自带的城市热岛示例。打开本地案例库，列出最值得我看的三页，告诉我理由。
```

## 交稿前还能帮什么忙

| 你手上有…… | 可以直接这样说 |
| --- | --- |
| 一份比赛通知 | “找今年的官方模板和评分表，把容易漏交的附件列出来。” |
| 一版申报书 | “按评分表读一遍，挑出评委最可能追问的三句话，标出缺什么证据。” |
| 一堆照片和图表 | “从我的原图里挑最能解释结构的几张，配好图注。缺的背景图再找高清图，注明出处。” |
| 快交的终稿 | “按模板排好 Word，导出 PDF，逐页检查图表跨页、文字溢出和匿名要求。” |

<details>
<summary><strong>展开看一页排好的 Word</strong> · 工程教学示例，含立体分解图和对照表</summary>

<p align="center"><img src="examples/engineering-preview.png" width="630" alt="读码工位工程示例，包含分层结构图、图注和对照表"></p>

示例数据为虚构。填写真实项目时使用自己的证据。导出 PDF 需要 LibreOffice 或 Windows 版 Word。[复现示例](references/commands.md)

</details>

## 案例库有多大？

这版实测从挑战杯和国创赛名单提取了 **9,183 条项目线索**。另有 **57 条展示与报道**，以及来自数模、科研、写作和商业研究等赛事的 **16 份获奖全文**。同一个项目可能同时出现在名单和报道里。**目前这两项国内赛事还没有核实到可收录的完整参赛原稿。**

案例库在你自己的电脑上。下次使用时可以自动检查更新，找到并核实的新作品也能加进去。想查其他国家或小众比赛，直接给赛事原名或官网。[查看来源和收录范围](references/case-library.md)

## 常见问题

**只有一个想法，能用吗？** 可以。说清做给谁、解决什么困难就能找案例。比赛还没定，也可以先让它筛选适合你的赛事。

**可以照着获奖稿写吗？** 可以比较写法和图表安排。数据、照片、成果都用自己的，并先核对当届比赛的 AI 使用规则。

**发现遗漏的好作品？** 欢迎[提交公开来源](https://github.com/2011185725jk-ctrl/write-competition-application/issues/new)，附上赛事、年份、组别和主办方链接。请勿上传私有项目书。

[安装与命令](references/commands.md) · [获奖稿怎么分析](references/award-learning.md) · [下载与配图](references/auto-production.md) · [全球赛事](references/global-playbook.md) · [更新记录](CHANGELOG.md) · [MIT](LICENSE)
