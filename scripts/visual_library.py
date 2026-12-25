"""Build and query a private visual index. Never upload the user's files."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import posixpath
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZipFile

from lxml import etree
from PIL import Image, ImageDraw, ImageOps

IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}
TYPES = IMAGES | {".pdf", ".docx", ".pptx"}
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
MAX_BYTES = 80 * 1024 ** 2


def office_images(path):
    """Only local package relationships. Preserve every occurrence and nearby text."""
    with ZipFile(path) as z:
        xml = etree.XMLParser(resolve_entities=False, no_network=True)
        for part in sorted(z.namelist()):
            if not re.fullmatch(r"word/(document|header\d+|footer\d+)\.xml|ppt/slides/slide\d+\.xml", part):
                continue
            folder, name = posixpath.split(part)
            rels = f"{folder}/_rels/{name}.rels"
            if rels not in z.namelist():
                continue
            targets = {
                rel.get("Id"): posixpath.normpath(posixpath.join(folder, unquote(rel.get("Target")))).lstrip("/")
                for rel in etree.fromstring(z.read(rels), xml)
                if rel.get("Type", "").endswith("/image") and rel.get("TargetMode") != "External"
            }
            root = etree.fromstring(z.read(part), xml)
            nodes = [root] if folder == "ppt/slides" else root.xpath('.//*[local-name()="p" and namespace-uri()="http://schemas.openxmlformats.org/wordprocessingml/2006/main"]')
            texts = ["".join(n.xpath('.//*[local-name()="t"]/text()')).strip() for n in nodes]
            for i, node in enumerate(nodes):
                for elem in node.iter():
                    rid = elem.get(NS_REL + "embed") or elem.get(NS_REL + "id")
                    if rid not in targets:
                        continue
                    media = targets[rid]
                    location = f"{part}#{i+1} {media}"
                    context = " ".join(t[:180] for t in texts[max(0, i-1):i+2])
                    if media not in z.namelist() or z.getinfo(media).file_size > MAX_BYTES:
                        yield location, context, None
                    else:
                        yield location, context, z.read(media)


def sources(path, pdf_mode):
    if path.suffix.lower() in IMAGES:
        yield "original", "", path.read_bytes() if path.stat().st_size <= MAX_BYTES else None
    elif path.suffix.lower() == ".pdf":
        import pymupdf
        with pymupdf.open(path) as doc:
            for page in doc:
                context = page.get_text()[:1200]
                if pdf_mode in ("both", "pages"):
                    scale = min(2, 2400 / max(page.rect.width, page.rect.height))
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
                    yield f"page={page.number+1}", context, pix.tobytes("png")
                if pdf_mode in ("both", "images"):
                    for xref in dict.fromkeys(im[0] for im in page.get_images()):
                        data = doc.extract_image(xref)
                        yield f"page={page.number+1} xref={xref}", context, data.get("image") if data else None
    else:
        yield from office_images(path)


def save_preview(data, dest):
    if not data or len(data) > MAX_BYTES:
        raise ValueError("missing or over 80 MiB")
    with Image.open(io.BytesIO(data)) as original:
        if original.width * original.height > 60_000_000:
            raise ValueError("over 60 MP")
        im = ImageOps.exif_transpose(original)
        size = im.size
        im.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
        rgba = im.convert("RGBA")
        preview = Image.new("RGB", im.size, "white")
        preview.paste(rgba, mask=rgba.getchannel("A"))
        preview.save(dest)
        return size


def recognize(paths, engine, language):
    if engine == "windows":
        with tempfile.TemporaryDirectory() as folder:
            manifest = Path(folder) / "paths.json"
            manifest.write_text(json.dumps([str(p) for p in paths]), encoding="utf-8")
            cmd = ["powershell.exe", "-NoProfile", "-NonInteractive", "-File",
                   str(Path(__file__).with_name("windows_ocr.ps1")), "-Manifest", str(manifest)]
            if language:
                cmd.extend(["-Language", language])
            run = subprocess.run(cmd, capture_output=True, timeout=60 + 20 * len(paths))
            if run.returncode:
                raise RuntimeError(run.stderr.decode("utf-8", "replace")[:400])
            return [json.loads(s) for s in run.stdout.decode("utf-8-sig").splitlines() if s.strip()]
    results = []
    for path in paths:
        run = subprocess.run(["tesseract", str(path), "stdout", "-l", language or "chi_sim+eng"],
                             capture_output=True, encoding="utf-8", errors="replace", timeout=90)
        results.append({"error": run.stderr[:400]} if run.returncode else {"text": run.stdout})
    return results


def sheets(out, items, prefix):
    paths = []
    for start in range(0, len(items), 12):
        batch = items[start:start+12]
        canvas = Image.new("RGB", (1080, 280 * ((len(batch)+2)//3)), "#eef1f5")
        draw = ImageDraw.Draw(canvas)
        for j, item in enumerate(batch):
            x, y = j % 3 * 360, j // 3 * 280
            draw.rectangle((x+4, y+4, x+355, y+275), fill="white")
            with Image.open(out / item["preview"]) as im:
                im.thumbnail((338, 226), Image.Resampling.LANCZOS)
                canvas.paste(im, (x+(360-im.width)//2, y+(240-im.height)//2))
            draw.text((x+14, y+246), f"{item['id']}    {item['width']} x {item['height']}",
                      fill="#173954", font_size=16)
        target = out / f"{prefix}-{start//12+1:03}.jpg"
        canvas.save(target, quality=90)
        paths.append(target.name)
    return paths


def build(args):
    out = args.out.resolve()
    (out / "preview").mkdir(parents=True, exist_ok=True)
    unique, errors, inputs = {}, [], set()
    for root in args.inputs:
        if not root.exists():
            errors.append({"source": str(root), "error": "missing"})
        for path in root.rglob("*") if root.is_dir() else [root]:
            if path.is_file() and out not in path.resolve().parents and path.suffix.lower() in TYPES:
                inputs.add(path.resolve())
    for path in sorted(inputs):
        try:
            for location, context, data in sources(path, args.pdf_mode):
                src = {"file": str(path), "location": location, "context": context.strip()}
                try:
                    key = hashlib.sha256(data or b"").hexdigest()
                    if key not in unique:
                        name = f"V{key[:12]}"
                        target = f"preview/{name}.png"
                        w, h = save_preview(data, out / target)
                        unique[key] = {"id": name, "sha256": key, "width": w, "height": h,
                                       "preview": target, "sources": [], "ocr": ""}
                    unique[key]["sources"].append(src)
                except Exception as exc:
                    errors.append({**src, "error": str(exc)})
        except Exception as exc:
            errors.append({"source": str(path), "error": str(exc)})
    items = list(unique.values())
    if args.ocr != "none" and items:
        try:
            results = recognize([out / x["preview"] for x in items], args.ocr, args.lang)
            for x, result in zip(items, results, strict=True):
                x["ocr"] = result.get("text", "")
                if result.get("error"):
                    errors.append({"source": x["id"], "error": result["error"]})
        except Exception as exc:
            errors.append({"ocr": args.ocr, "error": str(exc)})
    summary = {"input_count": len(inputs), "unique_count": len(items), "ocr": args.ocr,
               "sheets": sheets(out, items, "sheet"), "errors": errors}
    (out / "visuals.json").write_text(json.dumps({**summary, "items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 2 if errors or not items else 0


def compact(text):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text)).casefold()


def search(args):
    out = args.out.resolve()
    items = json.loads((out / "visuals.json").read_text(encoding="utf-8"))["items"]
    tags = json.loads(args.tags.read_text(encoding="utf-8-sig")) if args.tags else {}
    keywords = set(compact(term) for term in args.query if term.strip())
    hits = []
    for item in items:
        src = item["sources"]
        fields = {
            "tags": (5, str(tags.get(item["id"], ""))),
            "ocr": (4, item["ocr"]),
            "filename": (3, " ".join(Path(r["file"]).stem for r in src)),
            "context": (2, " ".join(r["context"] for r in src)),
        }
        reasons = {k: sorted(t for t in keywords if t in compact(v)) for k, (_, v) in fields.items()}
        score = sum(fields[k][0] * len(v) for k, v in reasons.items())
        if score:
            hits.append({**item, "score": score, "matches": {k:v for k,v in reasons.items() if v}})
    hits.sort(key=lambda row: (-row["score"], -row["width"] * row["height"]))
    best = hits[:args.limit]
    summary = {"hit_count": len(hits), "sheets": sheets(out, best, "match")}
    (out / "matches.json").write_text(json.dumps({**summary, "items": best}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser(description="本地图片、Word、演示文件和 PDF 图像目录与检索")
    parser.add_argument("inputs", nargs="*", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--pdf-mode", choices=["pages", "images", "both"], default="both")
    parser.add_argument("--ocr", choices=["none", "windows", "tesseract"], default="none")
    parser.add_argument("--lang", help="Windows 如 zh-Hans-CN，Tesseract 如 chi_sim+eng")
    parser.add_argument("--query", nargs="+")
    parser.add_argument("--tags", type=Path, help="视觉复核标签 JSON，按图片 ID 存放")
    parser.add_argument("--limit", type=int, default=24)
    args = parser.parse_args()
    if bool(args.inputs) == bool(args.query) or args.limit < 1:
        parser.error("指定素材路径建库，或仅用 --query 检索已有目录。limit 必须大于 0")
    return search(args) if args.query else build(args)


if __name__ == "__main__":
    raise SystemExit(main())
