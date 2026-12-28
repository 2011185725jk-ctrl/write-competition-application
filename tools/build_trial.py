"""Build the self-contained trial from public case metadata only. No network access."""
from base64 import b64encode
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

if __package__:
    from .awards.build import build as build_awards
    from .brand import MARK, illustration, write_banners
    from .collections_site import build_guides, list_guides
    from .english.build_en import render as english_search, projects
    from .review.site import integrate
    from .samples import build as build_samples
    from .review.content import questions
else:
    from awards.build import build as build_awards
    from brand import MARK, illustration, write_banners
    from collections_site import build_guides, list_guides
    from english.build_en import render as english_search, projects
    from review.site import integrate
    from samples import build as build_samples
    from review.content import questions


ROOT = Path(__file__).resolve().parents[1]
KINDS = {"showcase", "fulltext", "deck", "speech", "excerpt", "award_list"}
FIELDS = "key title year event track school country level award kind summary locator".split()


def link(value):
    if not isinstance(value, str) or re.search(r'[\s\\\x00-\x1f\x7f]', value):
        return ""
    try:
        url = urlsplit(value)
        if url.scheme == "https" and url.hostname and url.username is None and url.port in (None, 443):
            return value
    except ValueError:
        pass
    return ""


def cases():
    data = json.loads((ROOT / "references/case-sources.json").read_text(encoding="utf-8"))
    for row in data["cases"]:
        if row.get("verified") is not True or row.get("kind") not in KINDS:
            continue
        record = {k: row[k] for k in FIELDS if isinstance(row.get(k), str) and row[k].strip()}
        record["topics"] = [s for s in row.get("topics", []) if isinstance(s, str) and s.strip()]
        for field in ("page", "proof_url", "url"):
            if field == "url" and row.get("span"):
                continue
            if href := link(row.get(field)):
                record[field] = href
        if all(record.get(f) for f in ("title", "event", "award", "page", "proof_url")):
            yield record


def initial_examples(groups):
    """Keep first-party case links and source citations usable without JavaScript."""
    types = {"fulltext": "全文", "deck": "答辩演示", "speech": "答辩稿", "excerpt": "技术文档节选",
             "showcase": "项目介绍", "award_list": "获奖名单"}
    articles = []
    for group in groups[:6]:
        label = " · ".join(filter(None, [group["year"], group["zhEvent"], group["originalAward"], group["school"]]))
        sources = {d["url"]: types[d["kind"]] for d in group["docs"]}
        for d in group["docs"]:
            sources.setdefault(d["proof"], "核对奖项")
        links = "".join(
            f'<a href="{escape(href)}" rel="noreferrer noopener" target="_blank">{escape(name)} ↗</a>'
            for href, name in sources.items())
        articles.append(
            f'<article><p class="eyebrow">{escape(label)}</p><h3>{escape(group["original"])}</h3>'
            f'<p class="summary">{escape(group["zhNote"])}</p><div class="links">{links}</div></article>')
    return "\n".join(articles)


def main():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.document_style import STYLES
    (ROOT/"scripts/review/styles.json").write_bytes(
        (json.dumps(STYLES, ensure_ascii=False, indent=2) + "\n").encode("utf8"))
    rows = list(cases())
    if not rows:
        raise ValueError("No verified public case metadata found")
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    html = Path(__file__).with_name("trial-template.html").read_text(encoding="utf-8")
    keys = [r.get("key", "") for r in rows]
    if len(set(keys)) != len(keys) or not all(re.fullmatch(r"[a-zA-Z0-9._-]+", k) for k in keys):
        raise ValueError("Public entries need unique link-safe keys")
    write_banners(ROOT)
    en = ROOT / "docs/en/index.html"
    en.parent.mkdir(parents=True, exist_ok=True)
    en.write_bytes(english_search(rows, MARK, illustration()).encode())
    library = {"projects": projects(rows), "questions": questions(extra=True)}
    (ROOT / "references/project-review.json").write_bytes(
        (json.dumps(library, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    build_guides(ROOT / "docs", rows, MARK)
    build_awards(rows, MARK)
    build_samples()
    from tools.build_defense import build as build_defense, practice
    build_defense(MARK)
    practice()
    html = html.replace("@GUIDES@", list_guides())
    html = html.replace('@MARK@', MARK).replace('@FIGURE@', illustration())
    html = integrate(html, library["projects"], "zh")
    html = html.replace("@INITIAL@", initial_examples(library["projects"]))
    for tag in ("style", "script"):
        content, = re.findall(f"<{tag}>(.*?)</{tag}>", html, re.S)
        digest = b64encode(sha256(content.encode()).digest()).decode()
        html = html.replace("@" + tag.upper() + "_HASH@", digest)
    target = ROOT / "docs/index.html"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(html.replace("@COUNT@", str(len(rows))).replace("@DATA@", data).encode())
    print(f"Built docs/index.html and docs/en/index.html ({len(rows)} public records in each)")


if __name__ == "__main__":
    main()
