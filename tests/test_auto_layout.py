"""Exercise the document decision, its editable output and the cross-client tokens."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
from lxml import html

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_docx import build_document
from document_style import STYLES, choices, defaults, select_style


class Layout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.file = self.base / "application.docx"
        self.example = json.loads((ROOT / "examples/application-demo.json").read_text(encoding="utf8"))

    def test_materials_drive_layout(self):
        for title, expected in (
            ("社区访谈与公共图书馆等候时间调查", "scholar"),
            ("文创展陈作品集", "editorial"),
            ("Pricing, revenue and cash flow", "business"),
            ("工程设计与样机性能验证", "technical"),
            ("普通申报材料", "scholar"),
        ):
            self.assertEqual(select_style({"title": title})[0], expected)
        self.assertEqual(select_style({"blocks":[{"type":"diagram","spec":{"kind":"depth_layers"}}]})[0],
                         "technical")
        self.assertEqual(select_style({"blocks":[{"type":"table","style":"financial_ledger"}]})[0],"business")
        self.assertEqual(select_style({"blocks":[{"type":"figure_pair"}]})[0],"editorial")

    def test_explicit_and_print_overrides(self):
        spec = {"document_style":"editorial","title":"推理算法","heading_font":"Custom",
                "margins_cm":{"right":2.8},"blocks":[{"type":"paragraph","size":14}]}
        self.assertEqual(choices(spec)["name"], "editorial")
        result = defaults(spec, rules={"monochrome":True})
        self.assertEqual(result["theme"], "mono")
        self.assertEqual(result["heading_font"], "Custom")
        self.assertEqual(result["margins_cm"]["right"], 2.8)
        self.assertEqual(result["blocks"][0]["size"], 14)
        self.assertNotIn("theme", spec)
        self.assertNotIn("line_spacing", spec["blocks"][0])
        self.assertEqual(choices({"theme":"academic_blue"})["palette"], "academic_blue")
        with self.assertRaises(ValueError):
            select_style({"document_style":"unknown"})
        with self.assertRaises(ValueError):
            select_style({},rules={"monochrome":"false"})

    def test_a4_cover_table_and_anonymous_sample(self):
        build_document(self.example,self.file,self.base)
        doc = Document(self.file)
        self.assertAlmostEqual(doc.sections[0].page_width.cm, 21, places=2)
        self.assertEqual(doc.core_properties.author or "", "")
        self.assertEqual(doc.core_properties.title or "", "")
        self.assertTrue(doc.sections[0].different_first_page_header_footer)
        self.assertEqual(len(doc.tables),3)
        self.assertEqual(doc.tables[1].cell(2,3).text,"15.0%")
        self.assertTrue(doc.tables[1].rows[0]._tr.findall(".//"+qn("w:tblHeader")))
        self.assertFalse(any(rel.is_external for rel in doc.part.rels.values()))
        with ZipFile(self.file) as z:
            xml = z.read("word/document.xml").decode()
            self.assertIn(STYLES["scholar"]["accent"],xml)
            self.assertIn("SimSun",xml)
            self.assertNotIn('w:fill="17364F"',xml)

    def test_schemes_change_structure_and_preserve_values(self):
        rendered = {}
        for layout in STYLES:
            build_document({**self.example,"document_style":layout},self.file,self.base)
            doc = Document(self.file)
            self.assertEqual(doc.tables[1].cell(2,3).text,"15.0%")
            self.assertEqual(doc.paragraphs[0].text, self.example["cover"]["badge"])
            rendered[layout]=str(doc._element.xml)
        self.assertEqual(len(set(rendered.values())), len(STYLES))
        self.assertIn('w:val="double"', rendered["business"])
        self.assertNotIn('w:val="double"', rendered["scholar"])
        self.assertIn('w:val="center"',rendered["mono"])
        self.assertIn('w:val="left"',rendered["technical"])
        for rgb in re.findall(r'w:(?:color|fill)="([A-F0-9]{6})"|<w:color w:val="([A-F0-9]{6})"',rendered["mono"]):
            c = "".join(rgb)
            self.assertEqual(c,c[:2]*3)

    def test_shared_tokens_on_all_three_export_pages(self):
        self.assertEqual(json.loads((ROOT/"scripts/review/styles.json").read_text(encoding="utf8")),STYLES)
        for page in ("docs/index.html","docs/en/index.html","docs/awards/index.html"):
            doc=html.fromstring((ROOT/page).read_text(encoding="utf8"))
            self.assertEqual(json.loads(doc.get_element_by_id("formats").text),STYLES)

    @unittest.skipUnless(shutil.which("node"),"Requires Node.js")
    def test_node_inline_styles_and_redaction(self):
        for key in STYLES:
            folder=self.base/key
            result=subprocess.run(["node","scripts/review.cjs","--demo","speed","--style",key,
                                   "--out",str(folder),"--omit-brief"],cwd=ROOT,timeout=20,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            file,=folder.glob("*.docx")
            with ZipFile(file) as doc:
                body=doc.read("word/document.xml").decode()
                self.assertIn('w:w="11906" w:h="16838"',body)
                self.assertIn(STYLES[key]["accent"], body)
                self.assertIn(STYLES[key]["body"],doc.read("word/styles.xml").decode())
                self.assertNotIn("我的问题",body)
                self.assertNotIn("精度还在",body)
                self.assertNotIn('w:fill="17364F"',body)
                self.assertNotIn("cc19-bupt-deck",body)
            self.assertEqual(len(Document(file).tables),1)
