"""Query Openverse or Wikimedia Commons for public illustration candidates. No input file access."""
import argparse
from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://commons.wikimedia.org/w/api.php"
AGENT = "CompetitionApplication/6.0 (https://github.com/2011185725jk-ctrl/write-competition-application)"


def candidates(payload, min_width):
    if "error" in payload:
        raise ValueError(payload["error"].get("info", "Commons API error"))
    rows = []
    for page in payload.get("query", {}).get("pages", []):
        for info in page.get("imageinfo", []):
            if info.get("width", 0) < min_width or not info.get("mime", "").startswith("image/"):
                continue
            meta = info.get("extmetadata", {})

            def plain(key):
                raw = meta.get(key, {}).get("value", "")
                return html.unescape(re.sub("<[^>]*>", "", raw)).strip()

            rows.append({"title": page["title"], "rank": page.get("index", 0),
                         "page": info["descriptionurl"], "asset_url": info["url"],
                         "width": info["width"], "height": info["height"],
                         "author": plain("Artist"), "credit": plain("Credit"),
                         "license": plain("LicenseShortName"), "license_url": plain("LicenseUrl"),
                         "restrictions": plain("Restrictions"), "description": plain("ImageDescription")[:500],
                         "review": "pending"})
    return sorted(rows, key=lambda r: r["rank"])


def openverse(payload, min_width):
    rows = []
    for index, item in enumerate(payload["results"], 1):
        if (item.get("width") or 0) < min_width or item.get("mature"):
            continue
        rows.append({"title": item.get("title"), "rank": index, "page": item["foreign_landing_url"],
                     "asset_url": item["url"], "width": item.get("width"), "height": item.get("height"),
                     "author": item.get("creator"), "credit": item.get("attribution"),
                     "license": item.get("license"), "license_url": item.get("license_url"),
                     "review": "pending"})
    return rows


def main():
    parser = argparse.ArgumentParser(description="仅向所选公开图库 发送公开关键词，返回候选图来源及许可线索")
    parser.add_argument("--provider", choices=("openverse", "commons"), default="openverse")
    parser.add_argument("--public-query", required=True, help="公开搜索词，不得含未公开项目细节")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=12, choices=range(1, 31))
    parser.add_argument("--min-width", type=int, default=800)
    args = parser.parse_args()
    params = {"action": "query", "format": "json", "formatversion": 2, "generator": "search",
              "gsrnamespace": 6, "gsrsearch": args.public_query, "gsrlimit": args.limit,
              "prop": "imageinfo", "iiprop": "url|mime|size|extmetadata",
              "iiextmetadatafilter": "Artist|Credit|LicenseShortName|LicenseUrl|Restrictions|ImageDescription"}
    endpoint, parse = ENDPOINT, candidates
    if args.provider == "openverse":
        endpoint, parse = "https://api.openverse.org/v1/images/", openverse
        params = {"q": args.public_query, "page_size": args.limit}
    request = Request(endpoint + "?" + urlencode(params), headers={"User-Agent": AGENT})
    try:
        with urlopen(request, timeout=20) as response:
            rows = parse(json.load(response), args.min_width)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"本次检索失败，勿复用旧结果。可改查来源站点：{exc}\n")
    result = {"provider": args.provider, "query": args.public_query, "retrieved_utc": datetime.now(timezone.utc).isoformat(),
              "candidates": rows, "note": "逐张查看原页、授权和画面再决定是否采用。只能作外部说明图。"}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(rows)} candidates -> {args.out}")


if __name__ == "__main__":
    main()
