"""Check optional imports and the Word adapter without starting Office."""

from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pdf_utils
import render_pdf_preview as preview


class DocumentBackends(unittest.TestCase):
    def test_modern_pdf_backend(self):
        import pymupdf
        self.assertIn("pymupdf", pdf_utils.available_pdf_backends())
        self.assertNotIn("fitz", pdf_utils.available_pdf_backends())
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "demo.pdf"
            with pymupdf.open() as doc:
                doc.new_page().insert_text((40, 40), "Review demo")
                doc.save(p)
            extracted = pdf_utils.read_pdf_info(p)
            self.assertIn("Review demo", extracted["pages_text"][0])
            self.assertEqual(len(pdf_utils.render_pdf_to_pngs(p, Path(folder)/"pages", dpi=72)), 1)

    def test_word_paths_are_data_and_stale_preview_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "team's (A&B) 图.docx"
            from docx import Document
            Document().save(source)
            target = Path(folder) / "old.pdf"
            target.write_bytes(b"unrelated")
            return_ok = SimpleNamespace(returncode=0, stderr="", stdout="")

            def convert(cmd, **kwargs):
                self.assertNotIn(str(source), str(cmd))
                self.assertNotIn(str(target), str(cmd))
                self.assertIn("-NonInteractive", cmd)
                self.assertNotIn(".Fields.Update()", cmd[-1])
                self.assertIn(".UpdatePageNumbers()", cmd[-1])
                env = kwargs["env"]
                self.assertEqual(Path(env["WCA_PREVIEW_SOURCE"]), source.resolve())
                fresh = Path(env["WCA_PREVIEW_OUTPUT"])
                self.assertNotEqual(fresh, target)
                fresh.write_bytes(b"%PDF-1.7\n")
                return return_ok

            with patch.object(preview.sys, "platform", "win32"), \
                    patch.object(preview.shutil, "which", return_value="powershell.exe"), \
                    patch.object(preview.subprocess, "run", return_value=return_ok) as run:
                self.assertFalse(preview.export_with_word_com(source, target)[0])
                self.assertEqual(target.read_bytes(), b"unrelated")
                run.side_effect = convert
                self.assertTrue(preview.export_with_word_com(source, target)[0])
                self.assertEqual(target.read_bytes(), b"%PDF-1.7\n")
