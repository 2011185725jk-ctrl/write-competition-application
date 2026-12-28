#!/usr/bin/env python3
"""Export a DOCX to PDF (via LibreOffice or Windows Word COM) and render PNG page previews."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from pdf_utils import render_pdf_to_pngs
from material_download import check_preview_input


def export_with_libreoffice(docx_path: Path, pdf_path: Path) -> bool:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return False
    check_preview_input(docx_path)
    out_dir = pdf_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    # Isolate the export so a stale PDF cannot masquerade as the latest render.
    with tempfile.TemporaryDirectory(dir=out_dir) as temp:
        profile = (Path(temp) / "profile").as_uri()
        cmd = [soffice, f"-env:UserInstallation={profile}", "--headless", "--convert-to",
               "pdf", "--outdir", temp, str(docx_path)]
        proc = subprocess.run(cmd, capture_output=True, timeout=180)
        generated = Path(temp) / (docx_path.stem + ".pdf")
        if proc.returncode == 0 and generated.is_file() and generated.stat().st_size:
            generated.replace(pdf_path)
            return True
    return False


def export_with_word_com(docx_path: Path, pdf_path: Path) -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, "not_windows"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    # Use a fixed script. Paths are data and may contain apostrophes or other punctuation.
    shell = shutil.which("powershell.exe")
    if not shell:
        return False, "powershell_unavailable"
    check_preview_input(docx_path)
    ps_script = (
        "$ErrorActionPreference = 'Stop'; "
        "$word = New-Object -ComObject Word.Application; "
        "try { "
        "  $word.Visible = $false; "
        "  $word.AutomationSecurity = 3; "
        "  $word.DisplayAlerts = 0; "
        "  $previous = $word.Options.UpdateLinksAtOpen; "
        "  try { "
        "    $word.Options.UpdateLinksAtOpen = $false; "
        "    $doc = $word.Documents.Open($env:WCA_PREVIEW_SOURCE, $false, $true, $false); "
        "    try { "
        "      foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }; "
        "      $doc.ExportAsFixedFormat($env:WCA_PREVIEW_OUTPUT, 17) "
        "    } finally { $doc.Close($false) } "
        "  } finally { $word.Options.UpdateLinksAtOpen = $previous } "
        "} finally { $word.Quit() }"
    )
    with tempfile.TemporaryDirectory(dir=pdf_path.parent) as tmp:
        fresh = Path(tmp) / "preview.pdf"
        env = dict(os.environ, WCA_PREVIEW_SOURCE=str(docx_path.resolve()),
                   WCA_PREVIEW_OUTPUT=str(fresh.resolve()))
        proc = subprocess.run(
            [shell, "-NoProfile", "-NonInteractive", "-Command", ps_script],
            env=env, capture_output=True, text=True, errors="replace", timeout=180,
        )
        if proc.returncode == 0 and fresh.is_file():
            with fresh.open("rb") as stream:
                ok = stream.read(5) == b"%PDF-"
            if ok:
                fresh.replace(pdf_path)
                return True, "ok"
    return False, (proc.stderr or proc.stdout or "no_new_pdf").strip()[:400]


def main() -> int:
    parser = argparse.ArgumentParser(description="将 DOCX 导出为 PDF 并渲染每页 PNG 供视觉验收")
    parser.add_argument("docx", type=Path)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--pages-dir", type=Path, help="输出每页 PNG 的目录")
    parser.add_argument("--dpi", type=int, default=120)
    args = parser.parse_args()

    docx_path = args.docx.resolve()
    pdf_path = args.pdf.resolve()
    if docx_path == pdf_path or pdf_path.suffix.lower() != ".pdf":
        raise SystemExit("请另存为 PDF，不可覆盖原件")
    if not docx_path.exists():
        raise SystemExit(f"DOCX 不存在：{docx_path}")

    engine = None
    error_detail = ""
    try:
        if export_with_libreoffice(docx_path, pdf_path):
            engine = "libreoffice"
        else:
            ok, detail = export_with_word_com(docx_path, pdf_path)
            if ok:
                engine = "microsoft_word_com"
            else:
                error_detail = detail
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    result: dict = {
        "docx": str(docx_path),
        "pdf": str(pdf_path),
        "pdf_exported": engine is not None,
        "engine": engine,
        "rendered_pages": [],
    }
    if engine is None:
        result["warning"] = "未找到可用的 LibreOffice 或 Word COM 渲染环境，未能生成 PDF。请勿声称完成分页验收。"
        if error_detail:
            result["detail"] = error_detail
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2

    if args.pages_dir:
        try:
            pngs = render_pdf_to_pngs(pdf_path, args.pages_dir.resolve(), dpi=args.dpi)
            result["rendered_pages"] = [str(p) for p in pngs]
            result["page_count"] = len(pngs)
        except Exception as exc:
            result["render_warning"] = str(exc)

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if "render_warning" in result else 0


if __name__ == "__main__":
    raise SystemExit(main())
