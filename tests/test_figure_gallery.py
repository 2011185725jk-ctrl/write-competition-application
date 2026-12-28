"""Ensure the public sample contains the same editable exercise as the preview."""
from pathlib import Path
import sys
import json
import unittest
from zipfile import ZipFile

from lxml import html
from docx import Document
from PIL import Image
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from original_graphics import validate,dimensions


class PublicSample(unittest.TestCase):
    def test_gallery_has_four_replayable_local_examples(self):
        root=ROOT/"docs/figures"
        doc=html.fromstring((root/"index.html").read_text(encoding="utf-8"))
        self.assertEqual(len(doc.xpath("//figure")),4)
        self.assertFalse(doc.xpath("//script|//form|//iframe|//img[starts-with(@src,'http')]"))
        self.assertTrue(all(i.get("alt") for i in doc.xpath("//img")))
        for item in doc.xpath("//figure"):
            path=item.xpath(".//a[@download]/@href")[0]
            recipe=validate(json.loads((root/path).read_text(encoding="utf-8")))
            with Image.open(root/item.xpath(".//img/@src")[0]) as image:
                self.assertEqual(image.size,dimensions(recipe))
                image.verify()
        self.assertIn("figures/",(ROOT/"docs/sitemap.xml").read_text(encoding="utf-8"))

    def test_public_word_and_pdf_are_the_anonymous_fictional_example(self):
        root=ROOT/"docs/figures"
        file=root/"illustrated-example.docx"
        word=Document(file)
        self.assertEqual(len(word.inline_shapes),4)
        self.assertFalse(word.core_properties.author)
        expected=json.loads((ROOT/"examples/illustrated-job.json").read_text(encoding="utf-8"))
        with ZipFile(file) as z:
            self.assertFalse(any("embedding" in n.lower() or "vba" in n.lower() for n in z.namelist()))
            for name in z.namelist():
                if name.endswith(".rels"):
                    self.assertNotIn(b'TargetMode="External"',z.read(name))
        with pymupdf.open(root/"illustrated-example.pdf") as pdf:
            self.assertEqual(len(pdf),3)
            self.assertFalse(pdf.metadata["author"])
            headings=[b["text"] for b in expected["project"]["blocks"] if b["type"]=="chapter_header"]
            for i,page in enumerate(pdf):
                compact="".join(page.get_text().split())
                self.assertIn(headings[i],compact)
                self.assertIn("模拟值",compact)
                self.assertEqual(len(page.get_image_info()),[1,2,1][i])
                with Image.open(root/f"page-{i+1}.webp") as image:
                    self.assertGreater(image.width,1100)
                    self.assertAlmostEqual(image.width/image.height,.707,places=2)
