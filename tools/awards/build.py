"""Build a standalone lookup from nine pinned result lists. Never read user projects.

Run tools/build_awards.py --library ../case-library for a fresh extraction.
Routine site builds use the checked-in, digest-verified public rows only.
"""
from base64 import b64encode
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path
import json
import re
import unicodedata
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAGE = ROOT / "docs/awards/index.html"
BASE = "https://2011185725jk-ctrl.github.io/write-competition-application/"
REPO = "https://github.com/2011185725jk-ctrl/write-competition-application"
# One new public edition requires an explicit review of the source, fields and totals.
# Order here defines presentation, never the award level of an individual row.
SOURCES = {
    "registry-inno25": ("g25", "国创赛", "2025 高教主赛道", 2706, 331),
    "registry-inno25r": ("r25", "国创赛", "2025 青年红色筑梦之旅", 662, 67),
    "registry-small": ("s14", "挑战杯 · 创业计划", "第十四届主体赛", 1797, 24),
    "registry-big18": ("b18", "挑战杯 · 学术科技", "第十八届", 1671, 50),
    "registry-big2": ("b17", "挑战杯 · 学术科技", "第十七届", 1233, 26),
    "registry-cc12-top": ("t12", "挑战杯 · 学术科技", "第十二届", 30, 4),
    "registry-cc12-first": ("f12", "挑战杯 · 学术科技", "第十二届", 101, 11),
    "registry-cc12-second": ("s12", "挑战杯 · 学术科技", "第十二届", 278, 34),
    "registry-cc12-third": ("d12", "挑战杯 · 学术科技", "第十二届", 705, 71),
}
PUBLISHERS = {
    "old.tiaozhanbei.net": "挑战杯旧站", "www.shzv.edu.cn": "高校转载",
    "oaapp.csu.edu.cn": "中南大学", "jjxy.hfut.edu.cn": "合肥工业大学",
    "gqt.sicnu.edu.cn": "四川师范大学",
}
AWARDS = "冠军 亚军 季军 金奖 银奖 铜奖 特等奖 一等奖 二等奖 三等奖".split()
PUBLIC_DIGEST = "ab717479d480c1657003730396ead6bced02a6f94e4deffd6363f1713b5fd75f"


def encoded(value):
    return (json.dumps(value, separators=(",", ":"), ensure_ascii=False)
            .replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026"))


def sources():
    records = json.loads((ROOT / "references/case-sources.json").read_text(encoding="utf8"))["rosters"]
    result = {}
    for row in records:
        key = row.get("key")
        if key not in SOURCES:
            continue
        url = urlsplit(row["url"])
        if (url.scheme != "https" or url.netloc not in PUBLISHERS or url.query or url.fragment
                or not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) or key in result):
            raise ValueError("Unexpected list metadata")
        result[key] = row
    if set(result) != set(SOURCES):
        raise ValueError("The reviewed list manifest is incomplete")
    return result


def checked(value, maximum):
    if (not isinstance(value, str) or not 2 <= len(value) <= maximum
            or re.search(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]|https?://|\d{8,}|[\w.-]+@[\w.-]+\.[a-z]{2,}", value, re.I)):
        raise ValueError("Review unexpected school or title before publication")
    return value


def public_rows(library):
    # Each parser reads only the title and institution columns. The local SQLite
    # database may contain personal additions and is deliberately never opened.
    from scripts.cn_rosters import extract
    manifest = sources()
    result = []
    for key, (code, _, _, count, maximum) in SOURCES.items():
        meta = manifest[key]
        file = Path(library) / "rosters" / (meta["sha256"] + ".pdf")
        if file.stat().st_size > 25_000_000:
            raise ValueError(f"Unexpected size for {key}")
        binary = file.read_bytes()
        if sha256(binary).hexdigest() != meta["sha256"]:
            raise ValueError(f"Changed list for {key}")
        parsed = extract(binary, meta["layout"])
        if len(parsed) != count:
            raise ValueError(f"Review the row count for {key} before publishing")
        for entry in parsed:
            page = int(re.fullmatch(r"p\.(\d+)", entry["locator"])[1])
            award = entry["award"]
            if not 1 <= page <= maximum or award not in AWARDS:
                raise ValueError(f"Unexpected page or award in {key}")
            region = int(entry.get("track") == "港澳地区")
            result.append([code, page, award, checked(entry["school"], 125),
                           checked(entry["title"], 250), region])
    return result


def digest(rows):
    return sha256(encoded(rows).encode()).hexdigest()


def load_snapshot():
    raw, = re.findall('<script id="roster" type="application/json">(.*?)</script>',
                      PAGE.read_text(encoding="utf8"), re.S)
    result = json.loads(raw)
    if digest(result) != PUBLIC_DIGEST:
        raise ValueError("Public index changed. Re-extract from pinned lists and review the diff.")
    return result


def norm(s):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).casefold())


def identity(event, year, award, school, title):
    return (event, year, award, norm(school), norm(title))


def catalog(rows, cases):
    if digest(rows) != PUBLIC_DIGEST:
        raise ValueError("Use only the reviewed result lists")
    manifest = sources()
    # A matching title and school can belong to two different competitions.
    featured = {identity(d["event"], d["year"], d["award"], d["school"], d["title"]): d
                for d in cases if d.get("school") and d["kind"] == "showcase"}
    counts = Counter(x[0] for x in rows)
    groups, related = {}, {}
    for key, (code, series, label, count, _) in SOURCES.items():
        if counts[code] != count:
            raise ValueError(f"Row count mismatch in {code}")
        src = manifest[key]
        groups[code] = {"series": series, "edition": label, "year": src["year"],
                        "file": src["url"], "name": src["event"],
                        "publisher": PUBLISHERS[urlsplit(src["url"]).netloc],
                        "count": count, "digest": src["sha256"]}
    ids = set()
    for i, (code, _, award, school, title, _) in enumerate(rows):
        group = groups[code]
        item = featured.get(identity(group["name"], group["year"], award, school, title))
        if item and (not item.get("track") or item["track"] in ("主体赛", "港澳地区")
                     or item["track"] in group["edition"]):
            if item["key"] in ids:
                raise ValueError("Multiple public lists matched one profile")
            ids.add(item["key"])
            related[str(i)] = item["key"]
    return {"sources": groups, "related": related, "awards": AWARDS}


def render(rows, cases, mark):
    data = catalog(rows, cases)
    links = []
    for code, meta in data["sources"].items():
        title = meta["series"] + " " + meta["edition"]
        if code.endswith("12"):
            title += " " + next(a[2] for a in rows if a[0] == code)
        links.append(f'<li><a href="{escape(meta["file"])}" rel="noreferrer noopener" target="_blank">'
                     f'{escape(title)} ↗</a><span>{meta["count"]:,} 条 · {meta["publisher"]}</span></li>')
    html = (HERE / "template.html").read_text(encoding="utf8")
    script = "\n".join(path.read_text(encoding="utf8").strip() for path in
                       (ROOT/"scripts/review/layout.js", ROOT/"scripts/review/word.js", HERE/"lookup.js", HERE/"page.js"))
    style = (HERE / "awards.css").read_text(encoding="utf8").strip()
    blocks = {"SOURCES": "\n".join(links), "BASE": BASE, "REPO": REPO, "MARK": mark,
              "COUNT": f"{len(rows):,}", "RELATED": str(len(data["related"])), "META": encoded(data),
              "CSS": style, "JS": script, "ROWS": encoded(rows),
              "FORMATS": encoded(json.loads((ROOT/"scripts/review/styles.json").read_text(encoding="utf8")))}
    for name, source in (("SCRIPT", script), ("STYLE", style)):
        blocks[name+"_HASH"] = b64encode(sha256(source.encode()).digest()).decode()
    return re.sub(r"@([A-Z_]+)@", lambda m: blocks[m[1]], html)


def build(cases, mark, library=None):
    rows = public_rows(library) if library else load_snapshot()
    result = render(rows, cases, mark)
    PAGE.parent.mkdir(exist_ok=True, parents=True)
    PAGE.write_bytes(result.encode())
    print(f"Built docs/awards/index.html ({len(rows):,} award records, {len(SOURCES)} result lists)")
