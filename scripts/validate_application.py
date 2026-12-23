#!/usr/bin/env python3
"""Validate a draft against constraints, blind-review leaks, ledger status, file size, heading sequence, style, and PDF pages."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from zipfile import BadZipFile, ZipFile

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from audit_docx_layout import TOP_CN_HEAD_RE, SEC_NUM_RE, check_heading_issues
from docx_xml_utils import (
    NS, W, PLACEHOLDER_RE, audit_extra_parts, editable_parts, load_part, paragraph_text,
)
from pdf_utils import read_pdf_info

PENDING_RE = re.compile(
    r"\[待(?:核实|补充|填写)[^\]]*\]|【待(?:核实|补充|填写)[^】]*】|待补充|此处填写|TBD|TODO|(?<![A-Za-z])XXX(?![A-Za-z])",
    re.I,
)
DONE_STATUSES = {"done", "verified", "confirmed", "complete", "已满足", "已核验", "已完成"}
NA_STATUSES = {"not_applicable", "n/a", "不适用", "无需"}

AI_BUZZWORDS = [
    "赋能", "抓手", "闭环", "生态", "颠覆", "全方位", "多维度", "高质量发展", "新质生产力",
]
SUPERLATIVE_TERMS = [
    "国际领先", "国内首创", "全球首创", "世界领先", "填补空白", "唯一", "绝对领先",
]
TYPO_PATTERNS = [
    ("重复百分号", re.compile(r"%%|％％")),
    ("连续句号", re.compile(r"。{2,}")),
    ("连续逗号", re.compile(r"，{2,}")),
]
AI_DISCLAIMER_RE = re.compile(
    r"本文件由.{0,30}(?:生成|自动化)|作为\s*AI|人工智能助手|write-competition-application|"
    r"Skill\s*(?:演示|能力|自动化)|仅供参考.{0,12}不构成|演示(?:占位)?设定|"
    r"非真实实绩|不代表真实.{0,8}业绩|正式(?:参赛|申报|提交)前(?:须|必须)替换"
)


def load_json(path: Path | None, default: dict) -> dict:
    if not path:
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check_core_metadata_nonempty(zf: ZipFile) -> list[str]:
    found: list[str] = []
    if "docProps/core.xml" in zf.namelist():
        try:
            root = load_part(zf, "docProps/core.xml")
            for elem in root.iter():
                tag = elem.tag.split("}")[-1]
                if tag in {"creator", "lastModifiedBy", "title"} and (elem.text or "").strip():
                    found.append(f"core.xml:{tag}={elem.text.strip()}")
        except Exception:
            pass
    if "docProps/app.xml" in zf.namelist():
        try:
            root = load_part(zf, "docProps/app.xml")
            for elem in root.iter():
                tag = elem.tag.split("}")[-1]
                if tag in {"Company", "Manager"} and (elem.text or "").strip():
                    found.append(f"app.xml:{tag}={elem.text.strip()}")
        except Exception:
            pass
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="检查申报书占位符、硬约束、文件体积、标题连续性、匿名禁用词、事实台账、AI腔与PDF页数")
    parser.add_argument("docx", type=Path)
    parser.add_argument("--brief", type=Path)
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--requirements", type=Path)
    parser.add_argument("--policy-alignment", type=Path, help="可选：政策符合性矩阵 CSV")
    parser.add_argument("--pdf", type=Path, help="用于页数、体积与 PDF 正文/元数据核验的渲染 PDF")
    parser.add_argument("--max-mb", type=float, default=20.0, help="上传文件体积上限（MB，默认 20.0）")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--visual-review", choices=("pending", "passed", "failed"), default="pending",
                        help="仅在已逐页人工/代理查看渲染稿后使用 passed")
    parser.add_argument("--no-style-check", action="store_true", help="跳过 AI 腔/夸大词与常见排版错漏提示")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict = {}

    docx_mb = round(args.docx.stat().st_size / (1024 * 1024), 2)
    metrics["docx_size_mb"] = docx_mb
    if docx_mb > args.max_mb:
        errors.append(f"DOCX 体积 {docx_mb} MB 超过上限 {args.max_mb} MB")

    try:
        with ZipFile(args.docx) as zf:
            if zf.testzip() is not None:
                errors.append("DOCX 压缩包损坏")
            names = zf.namelist()
            paragraphs = []
            headings = []
            for part in editable_parts(names):
                root = load_part(zf, part)
                for p in root.xpath(".//w:p", namespaces=NS):
                    text = paragraph_text(p).strip()
                    if text:
                        paragraphs.append(text)
                        if part == "word/document.xml" and not any(a.tag == W + "tc" for a in p.iterancestors()):
                            if len(text) <= 45 and (TOP_CN_HEAD_RE.match(text) or SEC_NUM_RE.match(text)):
                                if not re.match(r"^\d+\.\d+\s*(?:万|亿|元|%|％|kW|MW|kg|g|m|cm|L|个|台|人|倍|年|月)", text):
                                    headings.append(text)
    except (BadZipFile, OSError) as exc:
        raise SystemExit(f"无法读取 DOCX：{exc}") from exc

    full_text = "\n".join(paragraphs)
    compact_text = re.sub(r"\s+", "", full_text)
    metrics["non_whitespace_characters"] = len(compact_text)
    metrics["nonempty_paragraphs"] = len(paragraphs)

    hd_audit = check_heading_issues(headings)
    warnings.extend(hd_audit["issues"])
    metrics["heading_audit"] = hd_audit

    placeholders = sorted({m.group(0) for m in PLACEHOLDER_RE.finditer(full_text)})
    if placeholders:
        errors.append(f"存在未替换占位符：{', '.join(placeholders[:20])}")

    pending = sorted({m.group(0) for m in PENDING_RE.finditer(full_text)})
    if pending:
        errors.append(f"存在待补标记：{', '.join(pending[:20])}")

    brief = load_json(args.brief, {})
    constraints = brief.get("constraints", {}) or {}
    forbidden = [str(t) for t in (constraints.get("forbidden_terms") or []) if str(t).strip()]
    anonymous = brief.get("anonymous_review") is True
    if anonymous and not forbidden:
        warnings.append("匿名评审已开启，但 forbidden_terms 为空；请加入学校、学院、成员和指导教师姓名等。")
    for term in forbidden:
        if term in full_text:
            errors.append(f"发现禁用或匿名暴露词：{term}")

    with ZipFile(args.docx) as zf:
        for part in audit_extra_parts(zf.namelist()):
            try:
                part_text = "".join(load_part(zf, part).itertext())
            except Exception as exc:
                warnings.append(f"无法解析附加元数据部件 {part}：{exc}")
                continue
            for term in forbidden:
                if term in part_text:
                    errors.append(f"在 {part} 中发现禁用或匿名暴露词：{term}")
        if anonymous:
            media_leaks = [
                n for n in zf.namelist()
                if n.startswith("word/media/") and any(term in n for term in forbidden)
            ]
            for leak in media_leaks:
                errors.append(f"在嵌入媒体文件名中发现匿名暴露词：{leak}")
            meta_nonempty = check_core_metadata_nonempty(zf)
            if meta_nonempty:
                warnings.append("匿名评审已开启，但文档属性仍非空（建议清理作者/标题/单位信息）：" + "；".join(meta_nonempty))

    for term in constraints.get("required_terms") or []:
        if term and term not in full_text:
            errors.append(f"缺少要求出现的关键词/内容：{term}")

    max_chars = constraints.get("max_chars")
    if isinstance(max_chars, int) and max_chars > 0:
        metrics["max_chars"] = max_chars
        if metrics["non_whitespace_characters"] > max_chars:
            errors.append(f"非空白字符数 {metrics['non_whitespace_characters']} 超过上限 {max_chars}（统计口径需再与官方核对）")

    page_limit = constraints.get("page_limit")
    if args.pdf:
        if not args.pdf.exists():
            errors.append(f"指定 PDF 不存在：{args.pdf}")
        else:
            pdf_mb = round(args.pdf.stat().st_size / (1024 * 1024), 2)
            metrics["pdf_size_mb"] = pdf_mb
            if pdf_mb > args.max_mb:
                errors.append(f"PDF 体积 {pdf_mb} MB 超过上限 {args.max_mb} MB")
            try:
                pdf_info = read_pdf_info(args.pdf)
                pages = pdf_info["page_count"]
                metrics["pdf_pages"] = pages
                metrics["pdf_backend"] = pdf_info["backend"]
                pdf_meta_text = "\n".join(str(v) for v in (pdf_info["metadata"] or {}).values())
                pdf_body_text = "\n".join(pdf_info["pages_text"])
                for term in forbidden:
                    if term in pdf_meta_text:
                        errors.append(f"PDF 元数据中发现禁用或匿名暴露词：{term}")
                    if term in pdf_body_text:
                        errors.append(f"PDF 正文中发现禁用或匿名暴露词：{term}")
                if isinstance(page_limit, (int, float)) and page_limit > 0 and pages > page_limit:
                    errors.append(f"渲染页数 {pages} 超过上限 {page_limit}")
            except Exception as exc:
                errors.append(f"PDF 读取失败：{exc}")
    elif isinstance(page_limit, (int, float)) and page_limit > 0:
        warnings.append(f"设有页数上限 {page_limit}，但未提供渲染 PDF，页数尚未核验。")

    if not args.no_style_check:
        buzz_hits = {w: full_text.count(w) for w in AI_BUZZWORDS if full_text.count(w) > 0}
        total_buzz = sum(buzz_hits.values())
        metrics["style_buzzword_counts"] = buzz_hits
        if total_buzz >= 4 or any(c >= 3 for c in buzz_hits.values()):
            detail = "、".join(f"{w}({c})" for w, c in sorted(buzz_hits.items(), key=lambda kv: -kv[1]))
            warnings.append(f"高频模板/AI 腔词汇提示（共 {total_buzz} 次，建议改写为具体机制与证据）：{detail}")

        sup_hits = {w: full_text.count(w) for w in SUPERLATIVE_TERMS if full_text.count(w) > 0}
        if sup_hits:
            detail = "、".join(f"{w}({c})" for w, c in sup_hits.items())
            warnings.append(f"存在高风险绝对化/自评表述（须有查新/权威报告支撑，否则改写）：{detail}")

        for label, pat in TYPO_PATTERNS:
            hits = pat.findall(full_text)
            if hits:
                warnings.append(f"发现疑似排版错漏（{label}，共 {len(hits)} 处）。")

        disclaimer_hits = sorted(set(AI_DISCLAIMER_RE.findall(full_text)))
        metrics["ai_disclaimer_hits"] = disclaimer_hits
        if disclaimer_hits:
            warnings.append(
                "正稿中检测到 AI/工具元说明或免责性表述（正式提交稿应移除此类语句，将待补说明移入内部清单）："
                + "；".join(disclaimer_hits[:6])
            )

    ledger = load_json(args.ledger, {"facts": []})
    facts = ledger.get("facts", [])
    status_counts: dict[str, int] = {}
    ids = set()
    for fact in facts:
        fid = fact.get("id") or "(无 ID)"
        if fid in ids:
            errors.append(f"事实台账 ID 重复：{fid}")
        ids.add(fid)
        status = fact.get("status", "missing")
        status_counts[status] = status_counts.get(status, 0) + 1
        if status in ("missing", "unverified"):
            errors.append(f"事实 {fid} 状态为 {status}：{fact.get('statement', '')[:80]}")
        elif status == "verified" and not (fact.get("source_urls") or fact.get("evidence_files")):
            warnings.append(f"事实 {fid} 标为 verified，但未登记证据文件或来源 URL。")
        elif status == "estimated":
            warnings.append(f"事实 {fid} 为估算/预测值，请确认正文已标明假设与预测口径。")
    metrics["fact_status_counts"] = status_counts

    if args.requirements:
        with args.requirements.open("r", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        mandatory_open = []
        for row in rows:
            mandatory = str(row.get("mandatory", "")).strip().lower() in ("1", "true", "yes", "y", "是", "必填", "强制")
            status = str(row.get("status", "")).strip().lower()
            if mandatory and status not in DONE_STATUSES and status not in NA_STATUSES:
                mandatory_open.append(row.get("item") or row.get("id") or "(未命名要求)")
        metrics["requirements_rows"] = len(rows)
        if mandatory_open:
            errors.append("仍有强制规则未核验：" + "、".join(mandatory_open[:15]))
    else:
        warnings.append("未提供 requirements-matrix.csv，规则完成度未纳入自动检查。")

    if args.policy_alignment:
        with args.policy_alignment.open("r", encoding="utf-8-sig", newline="") as f:
            prows = list(csv.DictReader(f))
        metrics["policy_alignment_rows"] = len(prows)
        empty_evidence = [r.get("policy_doc", "(未命名)") for r in prows if not str(r.get("evidence_ids", "")).strip()]
        if empty_evidence:
            warnings.append("政策符合性表中存在未绑定证据 ID 的条目：" + "、".join(empty_evidence[:8]))

    if args.visual_review == "failed":
        errors.append("逐页视觉验收标记为 failed。")
    elif args.visual_review == "pending":
        warnings.append("尚未确认逐页视觉验收；自动检查通过也不能据此称为可提交终稿。")

    result = {
        "docx": str(args.docx.resolve()),
        "passed": not errors,
        "visual_review": args.visual_review,
        "submission_ready": not errors and args.visual_review == "passed",
        "errors": errors,
        "warnings": warnings,
        "metrics": metrics,
        "note": "passed 仅表示自动检查通过；submission_ready 还要求显式确认逐页视觉验收，最终仍以组委会审核为准。",
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
