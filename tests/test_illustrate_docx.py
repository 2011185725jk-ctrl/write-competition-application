"""Read-only Word ingestion and non-destructive insertion using synthetic manuscripts."""
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from docx.shared import Inches
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from illustrate_docx import run,project,MAIN,RELS


class ExistingWord(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.source=self.root/"original.docx"
        self.doc=Document()
        self.doc.sections[0].header.paragraphs[0].text="Private original"
        self.doc.core_properties.author="Fictional team"
        self.doc.add_heading("Study",level=1)
        self.doc.add_paragraph("Total time (minutes): Group A = 3, Group B = 12.")
        self.doc.add_heading("Other details",level=2)
        self.doc.add_paragraph("This short paragraph must be preserved.")
        self.doc.save(self.source)
        self.out=self.root/"output"

    def test_default_pack_never_calls_office_or_overwrites(self):
        raw=self.source.read_bytes()
        with patch("prepare_submission.export_pdf",side_effect=AssertionError("Office")):
            report=run(self.source,self.out)
        self.assertEqual(self.source.read_bytes(),raw)
        self.assertEqual(report["source_sha256"],hashlib.sha256(raw).hexdigest())
        self.assertFalse(report["placements"])
        row=report["generated_visuals"][0]
        self.assertFalse(row["included"])
        self.assertEqual(row["spare_reason"],"pack")
        self.assertEqual(row["source_body_position"],2)
        self.assertNotIn("Fictional team",json.dumps(report))
        self.assertNotIn("Private original",json.dumps(report))
        self.assertFalse((self.out/"draft.docx").exists())
        self.assertTrue((self.out/row["path"]).is_file())
        with self.assertRaises(ValueError):
            run(self.source,self.out,True)

    def test_copy_preserves_original_word_parts_body_order_and_existing_photo(self):
        picture=BytesIO()
        Image.new("RGB",(601,205),"#134368").save(picture,"PNG")
        self.doc.add_picture(BytesIO(picture.getvalue()),width=Inches(3))
        self.doc.add_paragraph("Total duration (s): A = 6, B = 17.")
        self.doc.save(self.source)
        original=self.source.read_bytes()
        report=run(self.source,self.out,editable=True,render=False)
        self.assertEqual(self.source.read_bytes(),original)
        self.assertEqual(len(report["placements"]),1)
        target=self.out/"draft.docx"
        with ZipFile(self.source) as a,ZipFile(target) as b:
            self.assertIsNone(b.testzip())
            self.assertEqual({f for f in a.namelist() if a.read(f)!=b.read(f)},{MAIN,RELS})
            self.assertIn(picture.getvalue(),[b.read(f) for f in b.namelist() if f.startswith("word/media/")])
            self.assertNotIn(b"External",b.read(RELS))
        doc=Document(target)
        self.assertEqual(len(doc.inline_shapes),2)
        ids=[n.get("id") for n in doc.element.iter(qn("wp:docPr"))]
        self.assertEqual(len(set(ids)),2)
        self.assertEqual(doc.sections[0].header.paragraphs[0].text,"Private original")
        self.assertEqual(doc.core_properties.author,"Fictional team")
        texts=[p.text for p in doc.paragraphs]
        self.assertEqual([p.text for p in self.doc.paragraphs if p.text],[t for t in texts if t and not t.startswith("Illustration ")])
        self.assertIn("Illustration 1",texts[3])
        self.assertEqual(texts[4],"Other details")

    def test_plain_table_insertion_keeps_all_native_cells(self):
        tab=self.doc.add_table(rows=3,cols=2)
        for i,row in enumerate([["Region","Budget (USD)"],["North","-50"],["South","90"]]):
            for j,v in enumerate(row):
                tab.cell(i,j).text=v
        self.doc.save(self.source)
        report=run(self.source,self.out,True,render=False)
        self.assertEqual(len(report["placements"]),2)
        new=Document(self.out/"draft.docx")
        self.assertEqual(len(new.tables),1)
        self.assertEqual(new.tables[0].cell(1,1).text,"-50")
        self.assertTrue(new.paragraphs[-1].text.startswith("Figure 2"))

    def test_hidden_revised_and_protected_material_is_not_used(self):
        self.doc.paragraphs[1].runs[0].font.hidden=True
        self.doc.save(self.source)
        with self.assertRaisesRegex(ValueError,"hidden"):
            project(self.source.read_bytes(),False)
        self.doc.settings.element.append(OxmlElement("w:trackRevisions"))
        self.doc.save(self.source)
        with self.assertRaisesRegex(ValueError,"protected"):
            run(self.source,self.out,True)
        self.assertFalse(self.out.exists())

    def test_fixed_layout_and_ambiguous_max_pages_are_rejected(self):
        for rules in ({"locked_layout":True},{"max_pages":1},{"allow_generated":"false"},{"images":True},{"max_figures":-1}):
            with self.assertRaises(ValueError):
                run(self.source,self.out,True,rules=rules,render=False)
        self.assertFalse(self.out.exists())
        result=run(self.source,self.out,True,rules={"allow_generated":False},render=False)
        self.assertEqual(result["generated_visuals"],[])
        self.assertFalse((self.out/"draft.docx").exists())

    def test_fixed_columns_do_not_receive_a_free_width_picture(self):
        self.doc.sections[0]._sectPr.find(qn("w:cols")).set(qn("w:num"),"2")
        self.doc.save(self.source)
        with self.assertRaisesRegex(ValueError,"multi-column"):
            run(self.source,self.out,True)
        self.assertEqual(len(run(self.source,self.out)["generated_visuals"]),1)
