"""English labels and reading cues for the same reviewed sources as the Chinese site."""
from __future__ import annotations
from base64 import b64encode
from collections import defaultdict
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

if "." in (__package__ or ""):
    from ..collections_site import BASE, REPO
    from ..review.content import enrich, validate
    from ..review.site import integrate
else:
    from collections_site import BASE, REPO
    from review.content import enrich, validate
    from review.site import integrate

HERE = Path(__file__).resolve().parent
EVENTS = {
    "“挑战杯”全国大学生课外学术科技作品竞赛": ("Challenge Cup · Science & technology", "Challenge Cup China national 大挑 挑战杯"),
    "“挑战杯”中国大学生创业计划竞赛": ("Challenge Cup · Entrepreneurship", "business plans China national startup 小挑 挑战杯"),
    "中国国际大学生创新大赛": ("China International College Students’ Innovation Competition", "China innovation Internet+ startup entrepreneurship 国创赛 互联网+"),
    "CFA Institute Research Challenge": ("CFA Institute Research Challenge","finance equity research valuation cash flow investment business model analysis"),
    "MathWorks Math Modeling Challenge": ("MathWorks Math Modeling Challenge", "M3 mathematical modelling modeling M3C 数模 数学建模"),
    "全国大学生数学建模竞赛": ("China Undergraduate Mathematical Contest in Modeling", "CUMCM China modelling mathematical mathematics 数模"),
    "統計データ分析コンペティション": ("Statistical Data Analysis Competition", "Japan statistics Japanese quantitative research"),
    "Bell Burnell Society Science Essay Competition": ("Bell Burnell Society Science Essay Competition", "UK United Kingdom Cambridge"),
    "International Mathematical Modeling Challenge": ("International Mathematical Modeling Challenge","IMMC mathematical modelling modeling 数模 数学建模"),
    "Hazards and Disasters Student Paper Competition": ("Hazards and Disasters Student Paper Competition","Colorado natural disasters disaster risk"),
}
PRIZES = {"特等奖":"Grand prize","一等奖":"First prize","二等奖":"Second prize","三等奖":"Third prize",
          "金奖":"Gold","冠军":"Champion","全国金奖、最佳创意奖":"Gold and Best Creativity Award",
          "総務大臣賞":"Minister’s Award","全国一等奖（高校公开标注）":"First prize per university listing"}
BY_KIND = {"deck":"Presentation","fulltext":"Full text","showcase":"Project profile","speech":"Talk script",
           "excerpt":"Technical excerpt","award_list":"Award list"}
PRIORITY = ("cfa-rc-2026", "cc19-bupt-deck", "us-m31", "inno-ustb", "us-colo1", "gb-cam1", "jp-2025",
            "inno2021-xmx", "cc19-hust-speech", "us-m32", "us-m33")

def read_table(name, size):
    table = {}
    for n, line in enumerate(HERE.joinpath(name).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        columns = [a.strip() for a in line.split("|")]
        if len(columns) != size or not columns[0] or columns[0] in table:
            raise ValueError(f"{name} line {n} needs a unique key and {size} fields")
        table[columns[0]] = columns[1:]
    return table

def file_label(r):
    if r["key"] == "cc19-bupt-deck":
        return "Slides · PPTX"
    if r["key"] == "cc19-bupt-excerpt":
        return "Compilation · pp. 7–42"
    if r["key"] == "inno2021-xmx":
        return "Edited pitch"
    if r["key"] == "imm-2026":
        return "Award listing"
    ext = re.search(r"\.(pdf|pptx?|docx?)(?:[?#]|$)", r.get("url",""), re.I)
    if r["kind"] == "fulltext":
        label = "Report" if r["key"].startswith("cfa-") else ("Essay" if r["key"].startswith("gb-") else "Paper")
    elif r["kind"] == "deck":
        label = "Slides"
    else:
        label = BY_KIND[r["kind"]]
    return label + (" · " + ext[1].upper() if ext else "")

def projects(rows):
    titles = read_table("topics.txt", 4)
    schools = read_table("schools.txt", 3)
    seen, groups = set(), defaultdict(list)
    for r in rows:
        if not re.fullmatch("[a-zA-Z0-9._-]+", r["key"]) or r["key"] in seen:
            raise ValueError("Invalid public source ID")
        seen.add(r["key"])
        for field in ("page","proof_url","url"):
            if field == "url" and not r.get(field):
                continue
            url = urlsplit(r[field])
            if url.scheme != "https" or not url.hostname or url.username is not None or url.port not in (443, None):
                raise ValueError("Invalid public source")
        groups[(r["event"],r["year"],r.get("school",""),r["title"])].append(r)
    data = []
    for (event,year,school,original), matches in groups.items():
        matches.sort(key=lambda x: (x["key"] not in titles, x["kind"] != "fulltext", x["key"]))
        leader = matches[0]
        key = leader["key"]
        heading, extra, cue = titles.get(key, ("", "", ""))
        event_name, aliases = EVENTS.get(event,(event,""))
        org, acronym = schools.get(school, (school,""))
        display_event = ("China ‘Internet+’ Innovation & Entrepreneurship Competition"
                         if key == "inno2021-xmx" else event_name)
        topic = heading or (original.removesuffix(" — "+school) if school else original)
        if key.startswith("cc12-"):
            cue = "The Challenge Cup archive lists this project. Its legacy site may be unavailable. The awards list is linked separately."
        award = PRIZES.get(leader["award"], leader["award"])
        if leader.get("track") == "揭榜挂帅":
            award += " · Special track"
        terms = [event, aliases, extra, acronym, leader["award"], leader.get("track","")]
        if key == "inno2021-xmx":
            terms.append("第七届中国国际互联网+大学生创新创业大赛")
        docs = []
        for m in matches:
            terms.extend(m["topics"])
            docs.append({"key": m["key"], "label": file_label(m), "kind": m["kind"],
                         "url": m.get("url") or m["page"], "page": m["page"], "proof": m["proof_url"]})
        data.append({"id":key, "event":event_name, "label":display_event, "originalEvent":event,
                     "title":topic, "original":original, "award":award, "originalAward":leader["award"],
                     "school":school,"org":org,"year":year,"terms":" ".join(dict.fromkeys(terms)),
                     "note":cue, "docs":docs})
    data.sort(key=lambda g: (PRIORITY.index(g["id"]) if g["id"] in PRIORITY else len(PRIORITY),-int(g["year"]),g["title"]))
    return enrich(data, rows, titles)

def initial_results(data):
    """Keep the first six entries usable in a reader without JavaScript."""
    out = []
    for project in data[:6]:
        out.append('<article><div class="tags"><span>' + escape(project["year"] + " · " + project["label"]) +
                   '</span><span class="award">' + escape(project["award"]) + '</span></div>')
        out.append('<h3>' + escape(project["title"]) + '</h3>')
        for style, field in (("meta", "org"), ("note", "note")):
            if project[field]:
                out.append(f'<p class="{style}">{escape(project[field])}</p>')
        links = {d["url"]: d["label"] for d in project["docs"]}
        for d in project["docs"]:
            links.setdefault(d["proof"], "Award source ↗")
        out.append('<div class="links">')
        for url, label in links.items():
            out.append(f'<a href="{escape(url)}" target="_blank" rel="noreferrer noopener">{escape(label)}</a>')
        out.append('</div></article>')
    return "\n".join(out)


def paired(group):
    kinds = {d["kind"] for d in group["docs"]}
    return "deck" in kinds and bool(kinds & {"excerpt", "fulltext"})


def render(rows, mark, art):
    data = projects(rows)
    validate(data)
    if not data:
        raise ValueError("No reviewed records")
    content = json.dumps(data, ensure_ascii=False, separators=(",",":"))
    for needle, value in (("<",r"\u003c"),(">",r"\u003e"),("&",r"\u0026")):
        content = content.replace(needle, value)
    html = HERE.joinpath("browse.html").read_text(encoding="utf-8")
    html = integrate(html, data, "en")
    choices = {
        "BROWSER": HERE.joinpath("browse.js").read_text(encoding="utf-8").strip(),
        "FIGURE": art, "MARK": mark, "PROJECTS": str(len(data)), "RECORDS": str(len(rows)),
        "FULL": str(sum(r["kind"]=="fulltext" for r in rows)),
        "PAIRS": str(sum(map(paired, data))), "REPO": REPO, "BASE": BASE,
    }
    for token, value in choices.items():
        html = html.replace("@"+token+"@",value)
    for tag in ("style","script"):
        content_block, = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
        code = b64encode(sha256(content_block.encode()).digest()).decode()
        html = html.replace("@"+tag.upper()+"_HASH@", code)
    if re.findall(r"@(?!(?:DATA|INITIAL)@)[A-Z_]+@", html):
        raise ValueError("Unfilled template marker")
    return re.sub(r"@(DATA|INITIAL)@", lambda m: content if m[1]=="DATA" else initial_results(data), html)
