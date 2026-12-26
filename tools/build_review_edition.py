"""Create the text-only branch in a new folder, from the same reviewed metadata as Pages."""

import argparse
from collections import defaultdict
from pathlib import Path
import re
from urllib.parse import urlsplit

if __package__:
    from .build_trial import cases, ROOT
    from .english.build_en import projects
    from .review.content import HERE, questions, validate
else:
    from build_trial import cases, ROOT
    from english.build_en import projects
    from review.content import HERE, questions, validate

METHODS = {
    "climb": "Wall robots / 爬壁机器人", "speed": "Inference / 推理优化",
    "vision": "Detection / 监测与质检", "publishing": "Publishing / 文创出版",
    "heat": "Heat / 热浪建模", "model": "Modeling / 建模分析",
    "field": "Field trials / 农业与生态", "finance": "Equity research / 企业研究",
    "survey": "Social research / 社会调查", "hardware": "Engineering / 工程设计",
    "software": "Software / 软件系统", "essay": "Science writing / 科学写作",
}


def plain(value):
    return re.sub(r"([\\\[\]<>*_])", r"\\\1", " ".join(value.split()))


def reference(label, url):
    if urlsplit(url).scheme != "https" or re.search(r"[<>\s\\]", url):
        raise ValueError("Invalid citation")
    return "[" + plain(label) + "](<" + url + ">)"


def entry(g):
    lines = [
        "## " + g["id"], "",
        "**" + plain(g["original"]) + "**", "",
        plain(g["title"]) if g["title"] != g["original"] else "",
        plain(f"{g['year']}  {g['label']}  {g['award']}  {g['org']}"), "",
        plain(g["zhNote"]), "", plain(g["read"]), "",
    ]
    if g["caution"][0]:
        lines.extend([plain(" ".join(g["caution"])), ""])
    for d in g["docs"]:
        lines.append("- " + reference(d["label"], d["url"]) + "  (" + d["key"] + ")")
    for proof in dict.fromkeys(d["proof"] for d in g["docs"]):
        lines.append("- " + reference("Award record", proof))
    return "\n".join(lines)


def bundle():
    rows = list(cases())
    data = projects(rows)
    validate(data)
    checks = questions()
    by_method = defaultdict(list)
    for g in data:
        by_method[g["method"]].append(g)
    if set(by_method) - set(METHODS):
        raise ValueError("New method needs a label")
    files = {
        "LICENSE": (ROOT / "LICENSE").read_text(encoding="utf-8"),
        "SKILL.md": (HERE / "guide.md.in").read_text(encoding="utf-8"),
        "references/review.md": (HERE / "review.md").read_text(encoding="utf-8"),
        "references/examples.md": (HERE / "examples.md").read_text(encoding="utf-8"),
        "README.md": f"""# Competition Assistant, offline edition

**Find a useful precedent and leave with three things to check.** Describe a project in Chinese or English. The skill compares it with {len(data)} projects from {len(rows)} reviewed source records, then prepares an editable Markdown worksheet.

> Our robot can climb a flat wall but loses contact at outside corners. Which tests should go in our application?

[Read the examples](references/examples.md) or [browse topics](references/topics.md). You can also use the worksheet by hand. For an agent, add this folder as an Agent Skill named write-competition-application. Choose one edition per location.

这个分支只含说明和案例笔记。写一句选题，找相似项目，列出最值得补的三项证据。检索无需联网，原件与获奖依据由读者自行打开核对。完整版位于本仓库 main 分支，支持检索、下载和 Word 排版。

No code, network access or additional packages are required by this edition. References point to public sources which may change. The notes distinguish full texts from excerpts, talks, profiles and award lists. No third-party submissions are bundled. The MIT license covers this project's own material.
""",
    }
    index = ["# Subject index", "",
             f"{len(data)} projects. Pick the most specific subject, then review its local file.", ""]
    for method, members in by_method.items():
        label = METHODS[method]
        index.extend([f"## [{label}]({method}.md)", ""])
        detail = ["# " + label, "", "## Evidence questions", ""]
        for zh, en, _ in checks[method]:
            detail.extend([f"- **{zh[0]}**  {zh[1]}", f"  **{en[0]}**  {en[1]}"])
        for g in members:
            key = g["id"]
            index.append(f"- [{key}]({method}.md#{key}) {g['year']}  {plain(g['zhEvent'])}  "
                         f"{plain(g['subjects'])}  /  {plain(g['title'])}  ({', '.join(d['kind'] for d in g['docs'])})")
            detail.extend(["", entry(g)])
        files["references/" + method + ".md"] = "\n".join(detail)
        index.append("")
    files["references/topics.md"] = "\n".join(index)
    return {name: text.rstrip() + "\n" for name, text in files.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="A new folder or empty Git worktree")
    out = parser.parse_args().out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(child.name != ".git" for child in out.iterdir()):
        raise SystemExit("Choose a new, empty folder")
    files = bundle()
    for name, text in files.items():
        dest = out / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    print(f"Built {len(files)} text files in {out}")
