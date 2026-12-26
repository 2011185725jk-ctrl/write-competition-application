# 查一项国奖的原始出处

[直接查名单](https://2011185725jk-ctrl.github.io/write-competition-application/awards/) · [打开同题示例](https://2011185725jk-ctrl.github.io/write-competition-application/awards/#compare) · [按选题找作品](https://2011185725jk-ctrl.github.io/write-competition-application/)

先试试搜“清华大学 启华科技”。同一个题名能查到两个奖项。打开[第十四届挑战杯创业计划竞赛主体赛名单第 1 页](https://oaapp.csu.edu.cn/con/fileDownload/B838A21DBBAB4C938E045FABA3ED8E94#page=1)可见金奖，[2025 年国创赛高教主赛道名单第 42 页](https://www.shzv.edu.cn/cxcy/uploads/file/20260302/1784b622900357d113f445bdf697261d.pdf#page=42)可见银奖。引用时分别写清比赛、届次、赛道、学校、题名、奖项和出处。

## 给队友做一份核对表

1. 输入学校或选题。空格分开的词需同时命中。可以按届次和奖项缩小范围，或点击学校名继续查该校作品。
2. 选入最多 8 条，打开原页核对。页码从 PDF 首页算起。浏览器直接下载文件时，用阅读器跳到所示页。
3. 选择 Word 版式，下载可编辑的核对表。先填名单能证实的事实，找到正文后再写阅读笔记。没有看到获奖原稿时，保留空白。
4. 复制分享链接可让队友打开相同的公开记录。链接包含名单编号和记录位置，不含检索词、填写的笔记或本地文件。查找原件时，复制查找指令给装有完整版 Skill 的助手。

## 哪些比赛在内

| 赛事 | 届次或赛道 | 可检索记录 |
| --- | --- | ---: |
| 挑战杯课外学术科技作品竞赛 | 第十二、十七、十八届 | 4,018 |
| 挑战杯创业计划竞赛 | 第十四届主体赛 | 1,797 |
| 中国国际大学生创新大赛 | 2025 高教主赛道 | 2,706 |
| 中国国际大学生创新大赛 | 2025 青年红色筑梦之旅 | 662 |

合计 9,183 条，按名单行计数。同题在不同届次、赛道或赛事获奖时分别保留。58 条可另读[作品库](case-library.md)里的项目介绍。匹配时同时核对比赛、年份、奖项、学校、题名和可用的赛道信息。名单不计入全文，也不能用来判断项目的具体做法或给学校排名。

[九份 PDF 的出处](https://2011185725jk-ctrl.github.io/write-competition-application/awards/#sources)包括挑战杯旧站及高校转载。早期文件有文字层错字和断行。第十二届三等奖末项题名截断，未纳入。第十四届主体赛铜奖可解析的记录比表头少一条。遇到矛盾请回查主办方原件。另见[教育部 2025 年获奖通知](https://www.moe.gov.cn/srcsite/A08/s7056/202602/t20260227_1429516.html)。

## 维护者如何复核

从完整源码运行以下命令。第一步需联网，原件只保存在仓库外的本机目录。只想用网页时可跳过这一步。

```bash
python scripts/case_library.py sync --library ../case-library --pack china
python -B tools/build_awards.py --library ../case-library
python -B -m unittest discover -s tests -p "test_award_search.py"
```

构建程序按 [rosters 清单](case-sources.json)校验指定 PDF 的 SHA-256、页码、记录数和公开字段。它只取题名、学校、奖项、来源页和赛事分组，不读个人资料库、队员或指导教师列。网页不附第三方原文件。常规 `python -B tools/build_trial.py` 会核验并沿用已公开的名单快照，不联网。

新增名单前要复核出处、版面、首尾行、跨页项目和奖项分界。保留旧编号与顺序，避免已分享的链接指向其他记录。经人工复核后再更新记录总数、摘要和测试。
