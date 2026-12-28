# 答辩三问

[打开练习页](https://2011185725jk-ctrl.github.io/write-competition-application/defense/)　[带五张题卡的离线包](https://2011185725jk-ctrl.github.io/write-competition-application/defense/practice.zip)

## 先拿一句话练习

> 同样 60 件破损包装，旧方案识别出 48 件，新方案识别出 57 件。召回率从 80% 提高到 95%，提升了 15%。

先别改字。让队友指着表格问，分母取 60 还是 48？

- 新方案多识别出 9 件。9 ÷ 60 = 15%，两次召回率相差 **15 个百分点**。
- 与原来找出的 48 件比，9 ÷ 48 = **18.75%**。这是相对提升。
- 还剩 3 件漏检。若没有正常包装的测试记录，就无法说明误报情况。

这是一组虚构数据。网页可以对部分成对百分数、计数和比例做算术核对，不能判断数据是否真实、两次条件是否一致。遇到区间、多个分组、四舍五入或复杂表格，先核对原表。网页的通用追问来自本地题库，不能代替实际评审。

## 组会怎么用

1. 用「读入 Word / TXT」挑一个普通的 .docx 或 UTF-8 文本。也可以粘贴一段准备口头陈述的摘要。网页最多取 3000 个字符，长文优先找摘要标题。请核对实际读入内容，图片、脚注、修订、公式、隐藏字和表格都可能影响结果。
2. 点「生成三问」。方向判断有偏差时可以手选。每题可计时 60 秒，先答再打开「怎么回答」，用「记一句」写下要查的原始记录。
3. 下载 Word。自己的摘要默认不带原句与复算数值，**笔记会写进文件**。分享前自行复核。公开练习链接和题卡只含虚构题目。
4. 安装 Skill 后，可以把脱敏后的项目资料和排练单交给助手，请它逐项核对证据。先确认本届赛事的 AI、数据和外援规则。

页面不向服务器发送你的文字或文件。网页托管方仍会处理普通页面请求。打开链接或在第三方助手中使用资料时，另按相应服务的规则处理。不要提供未获授权的内容。

## 命令行

在完整技能目录用 Node.js 18 或以上版本运行。输出目录必须位于技能目录之外，且尚不存在。

```bash
node scripts/review.cjs --defense --demo vision --out ../rehearsal-example
node scripts/review.cjs --defense --brief ../summary.txt --out ../rehearsal-private --omit-brief
```

生成 `defense.docx`。示例名有 `vision`、`survey`、`venture`、`model` 和 `design`。命令行使用中文题库，只接收 UTF-8 纯文本。默认保留首题原句和可用的复算结果，`--omit-brief` 去掉两项。可用 `--style mono` 切到黑白打印版。原有的中英文选题对照命令仍按[项目对照指南](project-review.md)使用。

## 给助手的提示

只要求模拟口试时，每次只问一个与用户原句有关的问题，等待回答。区分确已提供的材料、可算出的值、还需要核实的事实。用户要求交付时，优先保留其原有模板，在单独的排练单标注需要补的证据位置。规则提示只是线索，逐项用原件复核。若赛事限制辅助，遵守当届要求。

[网页构建代码](https://github.com/2011185725jk-ctrl/write-competition-application/tree/main/tools/defense)与命令行共用 `scripts/review/defense.js` 和 `scripts/review/word.js`。开发时运行 `python tools/build_trial.py` 重建离线页和练习包。修改虚构题目后，需先用 Playwright、浏览器和 qrcode 在仓库根目录运行 `node tools/defense/cards.cjs`，再重建并验证题卡。
