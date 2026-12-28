"""Resolve editable document styles from the material, without changing project facts."""
from __future__ import annotations

from collections import Counter
import re
import unicodedata


# Shared source. tools/build_trial.py writes the matching JSON for the JavaScript client.
STYLES = {
  "scholar": {
    "label": ["学术研究", "Research"],
    "ink": "242321", "text": "282726", "muted": "635F5C", "line": "D9D4CD", "accent": "862D34", "pale": "F7F4F2",
    "heading": "Microsoft YaHei", "body": "SimSun", "latin": "Times New Roman", "display": "Cambria",
    "cover": "center", "table": "three_line", "pt": 12, "leading": 1.46, "gap": 6, "side": 2.35,
    "subjects": ["science","writing","modeling","survey","model","materials","essay","heat","field","public"],
    "signals": ["论文","样本","样品","访谈","文献","问卷","调研","调查","课题","实验","建模","误差","对照组","统计分析","survey","experiment","scientific","modeling","essay","interview","fieldwork"]
  },
  "technical": {
    "label": ["工程技术", "Engineering"],
    "ink": "181D22", "text": "292D31", "muted": "545D67", "line": "D2D7DC", "accent": "214D8E", "pale": "F3F5F8",
    "heading": "Microsoft YaHei", "body": "Microsoft YaHei", "latin": "Calibri", "display": "Calibri",
    "cover": "left", "table": "three_line", "pt": 10.5, "leading": 1.28, "gap": 5, "side": 2.05,
    "subjects": ["engineering","climb","hardware","software","vision","speed"],
    "signals": ["样机","工位","设计图","原型","电路","相机","机器人","模型推理","大模型","算法","架构","硬件","工艺","装备","装置","检测速度","性能验证","装配","延迟","工程设计","robot","prototype","device","processor","latency","hardware","machine","inference","engineering","pcb"]
  },
  "business": {
    "label": ["商业分析", "Business"],
    "ink": "1B2421", "text": "28302C", "muted": "56615A", "line": "CFD9D2", "accent": "22583E", "pale": "F2F5F1",
    "heading": "Microsoft YaHei", "body": "Microsoft YaHei", "latin": "Calibri", "display": "Cambria",
    "cover": "left", "table": "financial_ledger", "pt": 10.5, "leading": 1.31, "gap": 6, "side": 2.2,
    "subjects": ["venture","finance","business"],
    "signals": ["现金流","毛利","估值","财务","订单","商业模式","商业计划","创业计划","客户","销售","收入","成本","版税","盈利","融资","企业分析","估算单价","cash flow","forecast revenues","equity","finance","valuation","business plan","revenue","royalties","margin","pricing","payment"]
  },
  "editorial": {
    "label": ["文创与作品集", "Portfolio"],
    "ink": "2A2420", "text": "332B26", "muted": "675D55", "line": "DDD3C6", "accent": "924525", "pale": "FAF5ED",
    "heading": "SimSun", "body": "Microsoft YaHei", "latin": "Calibri", "display": "Cambria",
    "cover": "spread", "table": "editorial_minimal", "pt": 11, "leading": 1.37, "gap": 7, "side": 2.15,
    "subjects": ["design","publishing"],
    "signals": ["作品集","美术","绘本","非遗","视觉传达","出版","文创","摄影","展陈","插画","博物馆","艺术创作","工业设计","产品设计","typography","illustration","product design","curation","exhibition","museum","portfolio","book design"]
  },
  "mono": {
    "label": ["黑白印刷", "Monochrome"],
    "ink": "181818", "text": "222222", "muted": "535353", "line": "C6C6C6", "accent": "242424", "pale": "F4F4F4",
    "heading": "Microsoft YaHei", "body": "SimSun", "latin": "Times New Roman", "display": "Times New Roman",
    "cover": "center", "table": "three_line", "pt": 12, "leading": 1.43, "gap": 6, "side": 2.4,
    "subjects": [], "signals": []
  }
}
LEGACY = {"eco_teal", "academic_blue", "innovation_red"}


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (tuple, list)):
        for each in value:
            yield from _strings(each)


def _words(value):
    return unicodedata.normalize("NFKC", " ".join(_strings(value))).casefold()


def _evidence(text, profile):
    # One occurrence per term. Repeating a section title does not change the vote.
    return sum((bool(re.search(r"\b" + re.escape(t) + r"s?\b", text)) if t.isascii() else t in text)
               for t in profile["signals"])


def select_style(spec, *, family="", event="", rules=None, source_style=""):
    """Report a stable decision code without writing private excerpts to a log."""
    rules = rules or {}
    name = spec.get("document_style", "auto")
    if not isinstance(name, str) or (name != "auto" and name not in STYLES):
        raise ValueError("Choose document_style from auto, " + ", ".join(STYLES))
    if "monochrome" in rules and type(rules["monochrome"]) is not bool:
        raise ValueError("monochrome must be true or false")
    if rules.get("monochrome"):
        return "mono", "rule"
    if name != "auto":
        return name, "chosen"
    cover = spec.get("cover") or {}
    labels = [event, spec.get("title"), spec.get("doc_title"), spec.get("keywords"),
              cover.get("badge"), cover.get("title"), cover.get("subtitle"), cover.get("track_line")]
    fragments = []
    clues = Counter()
    for block in spec.get("blocks", []):
        kind = block.get("type", "paragraph")
        target = labels if kind in {"title", "chapter_header", "heading1", "heading2", "heading3"} else fragments
        target.extend([block.get("text"), block.get("caption"), block.get("headers")])
        if kind == "diagram" and block.get("spec", {}).get("kind") in {"depth_layers", "isometric_layers", "architecture_layers","cutaway","equipment","experiment"}:
            clues["technical"] = 4
        if kind == "table" and block.get("style") == "financial_ledger":
            clues["business"] = 4
        if kind == "figure_pair":
            clues["editorial"] = 1
    title, body = _words(labels), _words(fragments)
    if source_style in {"text_led", "tabular", "visual_led"}:
        hint = {"text_led": "scholar", "tabular": "business", "visual_led": "editorial"}[source_style]
        clues[hint] += 1
    scores = {}
    for key, style in STYLES.items():
        if key == "mono":
            continue
        scores[key] = (3 * (family in style["subjects"]) + 3 * min(4, _evidence(title, style))
                       + min(5, _evidence(body, style)) + clues[key])
    best = max(scores, key=scores.get)
    return (best, "material") if scores[best] else ("scholar", "general")


def choices(spec, **context):
    """Leave explicitly supplied fonts, legacy colors and per-block choices alone."""
    name, reason = select_style(spec, **context)
    style = STYLES[name]
    legacy = spec.get("theme") if spec.get("theme") in LEGACY else None
    use_legacy = bool(legacy) and name != "mono"
    return {"name": name, "basis": reason, "palette": legacy if use_legacy else name,
            "table": style["table"], "label": style["label"][0]}


def defaults(spec, **context):
    pick = choices(spec, **context)
    style = STYLES[pick["name"]]
    # New object, including per-block overrides. Do not mutate a caller's draft.
    result = {**spec, "document_style": pick["name"], "theme": pick["palette"]}
    if "preset" not in spec:
        result.setdefault("heading_font", style["heading"])
        result.setdefault("body_font", style["body"])
    result["margins_cm"] = {"left": style["side"], "right": style["side"], **(spec.get("margins_cm") or {})}
    blocks = []
    for source in spec.get("blocks", []):
        block = dict(source)
        kind = block.get("type", "paragraph")
        if kind == "paragraph":
            block.setdefault("size", style["pt"])
            block.setdefault("line_spacing", style["leading"])
            block.setdefault("space_after", style["gap"])
            block.setdefault("indent", pick["name"] in {"scholar", "mono"})
        elif kind == "table":
            block.setdefault("style", style["table"])
            block.setdefault("font_size", 10.5 if len(block.get("headers", [])) <= 5 else 9.5)
        elif kind == "diagram" and pick["name"] == "mono":
            block["spec"] = {**(block.get("spec") or {}), "theme": "mono"}
        blocks.append(block)
    result["blocks"] = blocks
    return result


def palette(name):
    """Return the same print-safe inks for native Word text and generated figures."""
    p = STYLES[name]
    ink, gray, accent, pale = p["ink"], p["muted"], p["accent"], p["pale"]
    positive, negative = ("545454", "202020") if name == "mono" else ("2E604C", "843D36")
    return {"ink": ink, "text": p["text"], "primary": accent, "secondary": accent, "accent": accent,
            "slate": gray, "muted": gray, "border": p["line"], "paper": pale,
            "light_bg": pale, "paper_warm": pale, "alt_row": pale,
            "blue": accent, "indigo": ink, "spruce": positive, "ochre": gray, "terra": negative,
            "callout_warn_bg": pale, "callout_warn_border": accent}
