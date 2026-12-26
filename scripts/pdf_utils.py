"""Cross-backend PDF extraction and optional page rendering helpers.

Supports pypdf, pymupdf, and pdfplumber so scripts work across
different Python environments without hard-failing on a single PDF library.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any


def _pymupdf():
    # The distribution named fitz is unrelated to PyMuPDF. Use its documented import.
    try:
        import pymupdf
    except (ImportError, OSError):
        return None
    return pymupdf


def available_pdf_backends() -> list[str]:
    backends = ["pymupdf"] if _pymupdf() is not None else []
    try:
        from pypdf import PdfReader
    except (ImportError, OSError):
        pass
    else:
        backends.append("pypdf")
    try:
        import pdfplumber
    except (ImportError, OSError):
        pass
    else:
        backends.append("pdfplumber")
    return backends


def read_pdf_info(path: Path) -> dict[str, Any]:
    """Return {'backend', 'page_count', 'pages_text', 'metadata'} for a PDF."""
    errors: list[str] = []

    # 1. PyMuPDF
    mod = _pymupdf()
    if mod is not None:
        try:
            with mod.open(str(path)) as doc:
                return {
                    "backend": "pymupdf",
                    "page_count": len(doc),
                    "pages_text": [page.get_text("text") or "" for page in doc],
                    "metadata": dict(doc.metadata or {}),
                }
        except Exception as exc:
            errors.append(f"pymupdf: {exc}")

    # 2. pypdf
    try:
        from pypdf import PdfReader
    except Exception:
        PdfReader = None
    if PdfReader is not None:
        try:
            reader = PdfReader(str(path))
            pages_text = [page.extract_text() or "" for page in reader.pages]
            meta = {str(k): str(v) for k, v in (reader.metadata or {}).items()}
            return {
                "backend": "pypdf",
                "page_count": len(reader.pages),
                "pages_text": pages_text,
                "metadata": meta,
            }
        except Exception as exc:
            errors.append(f"pypdf: {exc}")

    # 3. pdfplumber
    try:
        import pdfplumber
    except Exception:
        pdfplumber = None
    if pdfplumber is not None:
        try:
            with pdfplumber.open(str(path)) as pdf:
                pages_text = [page.extract_text() or "" for page in pdf.pages]
                meta = {str(k): str(v) for k, v in (pdf.metadata or {}).items()}
                return {
                    "backend": "pdfplumber",
                    "page_count": len(pdf.pages),
                    "pages_text": pages_text,
                    "metadata": meta,
                }
        except Exception as exc:
            errors.append(f"pdfplumber: {exc}")

    if errors:
        raise RuntimeError("PDF 读取失败：" + "；".join(errors))
    raise RuntimeError("未检测到可用 PDF 读取库；请安装 pymupdf 或 pypdf（pip install pymupdf 或 pip install pypdf）。")


def render_pdf_to_pngs(pdf_path: Path, out_dir: Path, dpi: int = 130, max_pages: int | None = None) -> list[Path]:
    """Render PDF pages to PNG images using PyMuPDF when available."""
    mod = _pymupdf()
    if mod is None:
        raise RuntimeError("需要安装 pymupdf 才能将 PDF 渲染为 PNG 页面预览（pip install pymupdf）。")

    out_dir.mkdir(parents=True, exist_ok=True)
    rendered: list[Path] = []
    scale = dpi / 72.0
    matrix = mod.Matrix(scale, scale)
    doc = mod.open(str(pdf_path))
    try:
        count = len(doc) if max_pages is None else min(len(doc), max_pages)
        for idx in range(count):
            page = doc[idx]
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            target = out_dir / f"page_{idx + 1:03d}.png"
            pix.save(str(target))
            rendered.append(target)
    finally:
        doc.close()
    return rendered
