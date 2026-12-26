"""Reviewed subject terms and evidence questions for the browser and text-only edition."""

from pathlib import Path
import re

HERE = Path(__file__).resolve().parent

def table(name, fields):
    for n, line in enumerate((HERE / name).read_text(encoding="utf-8").splitlines(), 1):
        if not line:
            continue
        parts = [s.strip() for s in line.split("|")]
        if len(parts) != fields or not all(parts[:3]):
            raise ValueError(f"Invalid {name} line {n}")
        yield parts


def questions(extra=False):
    groups = {}
    items = list(table("evidence.txt", 6))
    if extra:
        items.extend(table("fallback.txt", 6))
    for method, zh, en, tip, tip_en, terms in items:
        if not (terms and tip and tip_en):
            raise ValueError(f"Missing text for {method}")
        groups.setdefault(method, []).append([[zh, tip], [en, tip_en], terms])
    if any(len(rows) != 3 for rows in groups.values()):
        raise ValueError("Each method needs three review prompts")
    return groups


def enrich(data, rows, topics):
    subjects = {}
    for key, method, terms, note, cue in table("subjects.txt", 5):
        if key in subjects:
            raise ValueError(f"Duplicate subject {key}")
        subjects[key] = (method, terms, note, cue)
    by_key = {r["key"]: r for r in rows}
    for g in data:
        key = g["id"]
        source = by_key[key]
        method, terms, note, cue = subjects.get(key, ("", "", "", ""))
        g["method"] = method
        g["subjects"] = terms
        g["keywords"] = topics.get(key, ["", "", ""])[1]
        g["zhNote"] = note or source.get("summary", "")
        g["read"] = cue or g["note"]
        g["zhEvent"] = (
            "挑战杯创业计划竞赛" if "创业计划竞赛" in g["originalEvent"]
            else "挑战杯" + (" · 揭榜挂帅" if source.get("track") == "揭榜挂帅" else "") if "挑战杯" in g["originalEvent"]
            else "互联网+" if key == "inno2021-xmx"
            else "国创赛" if key.startswith("inno") else "CFA 研究挑战赛" if key.startswith("cfa-")
            else "M3 数学建模" if key.startswith("us-m3") else g["originalEvent"])
        g["legacy"] = key.startswith("cc12-")
        g["caution"] = (
            ["旧站可能暂停访问，阅读提示仅根据选题提出。", "The legacy site may be down. The question is based on the title."]
            if g["legacy"] else
            ["高校只公开了删节讲稿，未披露的合同条款留空。", "The university published an edited pitch. Leave undisclosed terms blank."] if key == "inno2021-xmx" else
            ["可核对高校指引中的专题页，未取得申报书、幻灯片或视频原件。",
             "A public feature page is available. The original entry, slides and video were not retrieved."]
            if key.startswith("cc17-wx-") else
            ["高校页面标注奖级，未独立核对队号。", "Award level per university, team number unconfirmed."] if key == "cn-gx-2009" else
            ["只核对到名单。", "Award list only."] if source["kind"] == "award_list" else
            ["仅有项目介绍，未取得申报书原件。", "Project profile only. The original application is unavailable."]
            if source["kind"] == "showcase" else ["", ""])
    return data


def validate(data):
    kinds = questions()
    for g in data:
        if (g["method"] not in kinds or not g["subjects"] or not g["keywords"] or not g["read"]
                or not g["zhNote"] or not re.fullmatch(r"[\w.-]+", g["id"])):
            raise ValueError(f"Review the subject, reading cues and evidence prompts for {g['id']}")
