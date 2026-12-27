"""Publish a gallery of actual Word renders, with version-pinned editable examples.

Create the images from the corresponding freshly rendered PDFs using --proofs.
tools/build_trial.py builds only HTML and does not require a renderer.
"""
import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
from pathlib import Path
import re

if __package__:
    from .collections_site import BASE, REPO
else:
    from collections_site import BASE, REPO

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/samples"
VERSION = "v11.4.1"
SAMPLES = [
    ("scholar", "社会调查", "申报书", "闭馆前的还书队伍", "application", ("封面", "预调查", "验证方案"),
     "表中横条按同列最大值缩放。先看两种排队方式下的等候人数，再看正式调查打算怎样排除客流差异。",
     "研究对象与数据均为教学设定。", "examples/application-demo.json"),
    ("technical", "工程技术", "试验记录", "侧向补光能减少重复扫码吗？", "engineering", ("结构与试验",),
     "按光学部件、读码单元和传送带分层标注。试验表列出两轮用时，单独说明目前还不能判断的结果。",
     "结构图为示意，数据为虚构。", "examples/engineering-job.json"),
    ("business", "商业分析", "商业计划书节选", "咖啡车一天卖几杯才保本？", "business", ("保本测算",),
     "结余栏的竖线标出零点，亏损向左、盈利向右。看完单杯成本，再比较日销 30、40 和 50 杯三种情形。",
     "成本、售价和销量均为示范假设。", "examples/business-demo.json"),
    ("editorial", "文创出版", "选题对照清单", "儿童绘本的设计费和版税", "editorial", ("案例清单",),
     "从《夏小满》的公开路演节选查付款方式。留出一列给自己的合同、打样和读者反馈记录。",
     "仅引用公开节选，清单由竞赛助手生成。", "#try-books"),
    ("mono", "黑白印刷", "选题对照清单", "机器人怎样转过墙角？", "mono", ("打印清单",),
     "用字重、行距和细线标出层级，适合黑白打印。保留原始出处，便于对照试验条件和实际结果。",
     "根据公开项目介绍制作，未取得团队申报书。", "#try-robot"),
]


def proofs(folder):
    import pymupdf
    OUT.mkdir(exist_ok=True)
    for key, _, _, _, file, labels, *_ in SAMPLES:
        with pymupdf.open(folder/(file+"-example.pdf")) as pdf:
            if len(pdf) != len(labels):
                raise ValueError(f"Review pagination for {key}")
            for i,page in enumerate(pdf,1):
                if page.rect.width >= page.rect.height or not page.get_text().strip():
                    raise ValueError(f"Review the page content for {key} {i}")
                pixmap=page.get_pixmap(matrix=pymupdf.Matrix(2,2),alpha=False)
                pixmap.save(OUT / f"{key}-{i}.png")


def render():
    template = (Path(__file__).parent/"samples.html").read_text(encoding="utf8")
    nav, options, panels = [], [], []
    for i, (key, category, kind, heading, file, labels, note, caveat, target) in enumerate(SAMPLES,1):
        url = BASE+target if target.startswith("#") else REPO+"/blob/"+VERSION+"/"+target
        action = "用这个例子试一次" if target.startswith("#") else "查看示例输入"
        nav.append(f'<a href="#{key}" data-key="{key}"><span>0{i}</span>{category}<small>{kind}</small></a>')
        options.append(f'<option value="{key}">{category} · {kind}</option>')
        images = []
        buttons = []
        for n,label in enumerate(labels,1):
            path = f"{key}-{n}.png"
            if not (OUT/path).is_file():
                raise ValueError(f"Missing reviewed Word render {path}")
            images.append(f'<a class="sheet" href="{path}" aria-label="放大{label}" target="_blank" rel="noopener noreferrer">'
                          f'<img src="{path}" width="1191" height="1684" alt="{heading}，{label}，第 {n} 页" '
                          f'loading="{"eager" if n==i==1 else "lazy"}"></a>')
            if len(labels)>1:
                buttons.append(f'<button data-page="{n}">{label}</button>')
        file_url = REPO + "/releases/download/" + VERSION + "/" + file + "-example.docx"
        if key in ("scholar", "business"):
            file_url = file+"-example.docx"
            url = REPO+"/blob/main/"+target
        panels.append(f'''<section id="{key}" aria-labelledby="title-{key}">
<div class="info">
<div class="kind">{escape(kind)}　/　{len(labels)} 页</div>
<h2 id="title-{key}">{escape(heading)}</h2><p>{escape(note)}</p>
<div class="actions"><a href="{file_url}" class="download">下载可编辑 Word ↓</a>
<a href="{url}">{action} ↗</a></div><p class="fine">{escape(caveat)}</p>
</div>
<div class="canvas"><div class="controls">{"".join(buttons)}<span>点击页面放大 ↗</span></div>
{"".join(images)}</div></section>''')
    content = (template.replace("@NAV@", "\n".join(nav)).replace("@OPTIONS@", "".join(options))
               .replace("@PANELS@", "\n".join(panels)).replace("@BASE@", BASE).replace("@REPO@", REPO))
    for tag in ("style","script"):
        code, = re.findall(f"<{tag}>(.*?)</{tag}>", content, re.S)
        content = content.replace("@"+tag.upper()+"_HASH@", b64encode(sha256(code.encode()).digest()).decode())
    return content


def build():
    (OUT/"index.html").write_bytes(render().encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--proofs",type=Path)
    args = parser.parse_args()
    if args.proofs:
        proofs(args.proofs)
    build()
