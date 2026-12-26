# 给选题找一份值得对照的作品

[在线试用](https://2011185725jk-ctrl.github.io/write-competition-application/) · [English](#working-with-a-brief) · [回到使用文档](commands.md)

在项目初期，最有用的参照往往是一个可以重复的比较。比如爬壁机器人换了关节，同一种墙面、同一个转角、相同负载下，改动前后各成功几次？[试读这个例子](https://2011185725jk-ctrl.github.io/write-competition-application/#try-robot)。北科大项目有公开介绍，判定你自己的改动是否有效仍要靠你自己的记录。

## 直接用网页

1. 写清楚研究对象、遇到的问题和想比较的结果。只有学校、年份或作品编号时，切换到“按关键词检索”。
2. 看推荐作品的材料类型，打开原文和获奖依据。正文、节选、讲稿、项目介绍与名单各能证明的内容不同。英文题名是辅助检索用的主题说明，引用时回到原始来源。
3. 看“Word 版式”给出的自动选择。可保留推荐，也可切换为学术研究、工程技术、商业分析、文创与作品集或黑白印刷。[查看实页样张](https://2011185725jk-ctrl.github.io/write-competition-application/samples/)。下载 Word，在最后一列补负责人、记录或文件名。若准备分享，先取消“Word 中保留我的选题原文”，导出的清单也会去掉从输入中提取的核对提示。相同主题词、推荐案例仍可能透露研究方向，外发前请自行检查。
4. 没有同题作品时，可从 15 个方向选一份通用清单。通用清单上没有获奖作品背书。需要扩大范围时，请用[完整案例库](case-library.md)另查。

网页的匹配和文档生成都在本机运行。链接只携带预设示例或公开案例的编号。点击外部出处、反馈或安装链接时会访问对应网站。页面不收集选题，也没有访客统计脚本。

## 在技能目录批量准备清单

只需 Node.js 18 或更新版本。将一段选题另存为技能目录外的 UTF-8 文本，最多 640 个字符。为每次生成指定不同的新目录，父目录需已存在。不会覆盖旧文件。

```bash
node scripts/review.cjs --brief ../topic.txt --out ../first-look
node scripts/review.cjs --demo speed --out ../sample --omit-brief
node scripts/review.cjs --brief ../topic.txt --worksheet materials --out ../lab-notes
node scripts/review.cjs --demo robot --style mono --out ../print-copy
node scripts/review.cjs --help
```

版式默认 `--style auto`，也支持 `scholar`、`technical`、`business`、`editorial` 和 `mono`。切换版式保留相同的来源和检查项。

自动模式输出最多三份 Word，每份对应一个项目。没有相近作品时给出提示，退出码为 2，不会创建空文件夹。指定 `--worksheet` 即可跳过匹配，按所选方向生成通用清单。运行出错时退出码为 1。若依赖缺失，核对是否拿到了完整压缩包。

## 匹配依据与局限

- 按比赛、年份、学校和项目题名合并同队材料。用中英文主题词、英文单词词形和中文题名片段匹配。按词在项目中的出现频率调整权重，合并重叠词，优先保留指定比赛和资料类型相符的结果。
- 每条依据都是题名、公开资料或编者给出的阅读提示。页面上出现的“已提到”只表示选题中包含有关词语。它不能证明实验已经完成。阅读提示也不能用来推断原作者没有公开的结论。
- 词典不认识的同义词可能漏匹配。同一个词在不同学科里也可能含义不同。网页不具备完整语义理解能力。重要的论文、资格、数据和页码仍需对照原件。
- 从源码仓库根目录运行 `node tools/evaluate_review.cjs --verbose`，可查看 [40 条开发样例](https://github.com/2011185725jk-ctrl/write-competition-application/blob/main/tests/fixtures/project_queries.json) 的逐条结果。22 条中文和 10 条英文选题有预先标记的参考项目，8 条无关或过泛的描述应不推荐。分别统计首条、前三条命中与无匹配的条数。多份参考时命中任一份即可。样例参与了开发调试，不能据此推算真实用户准确率、活跃人数或获奖概率。
- 完整源码用 `python -B tools/build_trial.py` 重建中英文站点和本地索引。`python -B tools/build_review_edition.py --out ../new-edition` 在空目录生成纯文本版。测试用 `python -B -m unittest discover -s tests`，安装 Node.js 后才能覆盖导出与检索用例。

## Working with a brief

[Try an example](https://2011185725jk-ctrl.github.io/write-competition-application/en/#try-speed) or run the commands in the installed skill directory with Node.js 18 or newer. Keep your UTF-8 text file outside the skill. Use a new output directory each time.

```bash
node scripts/review.cjs --demo heat --lang en --out ../heat-review
node scripts/review.cjs --brief ../brief.txt --lang en --omit-brief --out ../team-copy
node scripts/review.cjs --brief ../brief.txt --lang en --worksheet business --out ../pilot-review
```

The browser and the command use the same local index and produce editable Word tables. Review the material type, award record and reading note before citing a project. Each candidate has a separate worksheet. When nothing matches, choose a field to make an uncited worksheet. The redaction option removes the supplied brief and check-specific mentions. Shared topic labels and project names still reveal the general subject.

The matcher uses curated bilingual terms, title fragments and document frequency. It does not infer experimental results. The 40 public development examples help detect regressions. They are hand-authored cases used during tuning and cannot estimate real-world performance.
