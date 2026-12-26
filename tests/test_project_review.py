"""Verify the two self-contained trial pages and offline Node entry point."""

from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from docx import Document
from lxml import html

from tools.brand import MARK, illustration
from tools.build_trial import cases
from tools.collections_site import BASE
from tools.english.build_en import paired, projects, render
from tools.review.content import questions
from tools.review.site import encode

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


class PublicReview(unittest.TestCase):
    def test_identical_review_catalog_and_csp(self):
        rows = list(cases())
        groups = projects(rows)
        lib = json.loads((ROOT / "references/project-review.json").read_text(encoding="utf8"))
        self.assertEqual(lib, {"projects": groups, "questions": questions(extra=True)})
        self.assertEqual(sorted(r["key"] for r in rows), sorted(d["key"] for g in groups for d in g["docs"]))
        self.assertNotIn("private", {k for g in groups for k in g})
        for lang, file, uri in [("zh-CN", "docs/index.html", BASE), ("en", "docs/en/index.html", BASE+"en/")]:
            page = (ROOT/file).read_text(encoding="utf8")
            doc = html.fromstring(page)
            self.assertEqual(doc.get("lang"), lang)
            self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'), [uri])
            self.assertEqual(doc.xpath('//link[@hreflang="en"]/@href'), [BASE+"en/"])
            self.assertEqual(doc.xpath('//link[@hreflang="zh-CN"]/@href'), [BASE])
            self.assertEqual(len(doc.xpath('//*[@id]')), len(set(doc.xpath('//@id'))))
            self.assertFalse(doc.xpath('//form|//script[@src]|//iframe|//object|//base'))
            self.assertEqual(len(doc.xpath('//textarea[@id="brief" and @maxlength="640"]')), 1)
            self.assertEqual(json.loads(doc.get_element_by_id("entries").text), groups)
            self.assertEqual(json.loads(doc.get_element_by_id("prompts").text), lib["questions"])
            for section, group in zip(doc.xpath('//*[@id="list"]/article'), groups[:6], strict=True):
                self.assertEqual(set(section.xpath(".//a/@href")),
                                 {d[name] for d in group["docs"] for name in ("url", "proof")})
            self.assertNotRegex(page, r"@[A-Z_]{3,}@")
            self.assertIn("default-src 'none'", page)
            for tag in ("style", "script"):
                block, = re.findall(f"<{tag}>(.*?)</{tag}>", page, re.S)
                digest = b64encode(sha256(block.encode()).digest()).decode()
                self.assertIn(f"{tag}-src 'sha256-{digest}'", page)
                if tag == "script":
                    self.assertNotRegex(block, r"\b(fetch|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|indexedDB|eval|innerHTML|document\.write)\b")

    def test_english_fallback_stays_useful_offline(self):
        rows = list(cases())
        page = render(rows, MARK, illustration())
        self.assertEqual((ROOT / "docs/en/index.html").read_text(encoding="utf8"), page)
        data = projects(rows)
        self.assertEqual(len(data), len({g["id"] for g in data}))
        self.assertEqual(sum(map(paired, data)), 11)
        self.assertTrue(all(g["read"] and g["title"] and g["org"] == g["org"].strip() for g in data))
        doc = html.fromstring(page)
        first = doc.xpath('//*[@id="list"]/article')
        self.assertEqual([a.xpath("string(h3)") for a in first], [g["title"] for g in data[:6]])
        for element, project in zip(first, data):
            links = {d[k] for d in project["docs"] for k in ["url", "proof"]}
            self.assertEqual(set(element.xpath(".//a/@href")), links)
        for forbidden in ("../", "file://", "http://example.com", "https://login@example.com"):
            with self.assertRaises(ValueError):
                projects([dict(rows[0], proof_url=forbidden)])

    def test_safe_serialization(self):
        raw = {"q": "</script> & 🎓"}
        self.assertNotIn("<", encode(raw))
        self.assertNotIn("&", encode(raw))
        self.assertEqual(json.loads(encode(raw)), raw)


@unittest.skipIf(NODE is None, "Node.js is needed only for the review CLI and browser engine tests")
class LocalReview(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.out = self.folder / "reports"
        self.source = self.folder / "选题 & notes.txt"

    def cli(self, *args, status=0):
        p = subprocess.run([NODE, str(ROOT / "scripts/review.cjs"), *args, "--out", str(self.out)],
                           cwd=self.folder, capture_output=True, encoding="utf8", timeout=20)
        self.assertEqual(p.returncode, status, p.stderr + p.stdout)
        return p.stdout

    def document(self, path):
        with ZipFile(path) as data:
            self.assertIsNone(data.testzip())
            self.assertEqual(len(data.namelist()), 5)
            self.assertFalse(any(p.endswith((".bin", ".exe")) for p in data.namelist()))
        doc = Document(path)
        self.assertEqual(len(doc.tables), 1)
        self.assertEqual(len(doc.tables[0].rows), 4)
        self.assertEqual(len(doc.tables[0].columns), 3)
        self.assertTrue(all(c.text.strip() for r in doc.tables[0].rows for c in r.cells))
        return doc

    def test_paired_links_and_no_overwrite(self):
        self.cli("--demo", "speed")
        path, = self.out.glob("*.docx")
        doc = self.document(path)
        original = path.read_bytes()
        g = next(p for p in projects(list(cases())) if p["id"] == "cc19-bupt-deck")
        self.assertIn("16–19", "\n".join(p.text for p in doc.paragraphs))
        self.assertEqual({rel.target_ref for rel in doc.part.rels.values() if rel.is_external},
                         {d[k] for d in g["docs"] for k in ("url", "proof")})
        self.cli("--demo", "heat", status=1)
        self.assertEqual(path.read_bytes(), original)

    def test_escaping_and_redaction(self):
        query = "爬壁机器人 <表面> A&B 角度 90° 🧪 " + "模拟记录" * 60
        self.source.write_text(query, encoding="utf8")
        self.cli("--brief", str(self.source))
        path, = self.out.glob("*.docx")
        doc = self.document(path)
        self.assertIn(query, [p.text for p in doc.paragraphs])
        self.out = self.folder / "redacted"
        report = self.cli("--brief", str(self.source), "--omit-brief")
        self.assertNotIn("模拟记录", report)
        path, = self.out.glob("*.docx")
        doc = self.document(path)
        self.assertNotIn("模拟记录", "".join(p.text for p in doc.paragraphs))
        self.assertEqual({row.cells[2].text.strip() for row in doc.tables[0].rows[1:]}, {"待填写"})

    def test_no_false_source_on_unknown_topics(self):
        self.source.write_text("我想研究抗冲击阻尼凝胶的缓冲性能。", encoding="utf8")
        self.cli("--brief", str(self.source), status=2)
        self.assertFalse(self.out.exists())
        self.cli("--brief", str(self.source), "--worksheet", "materials")
        path, = self.out.glob("*.docx")
        doc = self.document(path)
        self.assertFalse(any(rel.is_external for rel in doc.part.rels.values()))
        self.assertIn("未引用获奖作品", "".join(p.text for p in doc.paragraphs))
        self.assertIn("样品", doc.tables[0].rows[1].cells[0].text)

    def test_invalid_paths_and_options(self):
        self.source.write_text("a"*641, encoding="utf8")
        self.cli("--brief", str(self.source), status=1)
        self.cli("--demo", "constructor", status=1)
        self.cli("--demo", "speed", "--worksheet", "prototype", status=1)
        self.cli("--demo", "robot", "--lang", "other", status=1)
        self.assertFalse(self.out.exists())

    def test_all_retrieval_fixtures(self):
        subprocess.run([NODE, "tools/evaluate_review.cjs", "--check"], cwd=ROOT,
                       capture_output=True, check=True, timeout=30)
