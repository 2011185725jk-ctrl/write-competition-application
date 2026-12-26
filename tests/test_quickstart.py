"""Exercise the public demo without a browser, network, private files or office suite."""
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from lxml import html

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import quickstart as demo


class Quickstart(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()

    def test_offline_editable_word_and_linked_sources(self):
        source = demo.EXAMPLE.read_bytes()
        with patch("socket.socket.connect", side_effect=AssertionError), \
                patch("prepare_submission.preview", side_effect=AssertionError), \
                patch("case_library.records", side_effect=AssertionError):
            out = demo.quickstart(self.base / "local example")
        self.assertEqual(out, self.base / "local example")
        original = out / "engineering-job.json"
        self.assertEqual(original.read_bytes(), source)
        job = json.loads((out / "input.json").read_bytes())
        self.assertFalse(job["case_library"])
        self.assertNotIn("max_pages", job["learning"]["rules"])
        self.assertEqual(job["learning"]["rules"]["max_figures"], 1)
        report = json.loads((out / "manifest.json").read_bytes())
        self.assertFalse(report.get("incomplete"))
        self.assertFalse(report["searches"])
        self.assertFalse(report["files"])
        self.assertEqual(report["strategy"]["family"], "engineering")
        self.assertFalse((out / "draft.pdf").exists())
        doc = Document(out / "draft.docx")
        self.assertEqual(len(doc.inline_shapes), 1)
        self.assertEqual(doc.tables[0].cell(2, 3).text, "12")
        self.assertTrue(any("侧向补光" in p.text for p in doc.paragraphs))
        with ZipFile(out / "draft.docx") as package:
            self.assertEqual(package.read("word/media/image1.png"), (out / "diagram.png").read_bytes())
        tree = html.fromstring((out / "index.html").read_text(encoding="utf-8"))
        links = set(tree.xpath("//@href|//@src"))
        self.assertTrue({"draft.docx", "engineering-job.json", "input.json", "diagram.png"} <= links)
        self.assertIn("虚构教学", tree.text_content())
        for link in links:
            self.assertTrue((out / link).resolve().is_relative_to(out))
            self.assertTrue((out / link).is_file())

    def test_cli_from_another_directory_preserves_previous_runs(self):
        old = self.base / "competition-demo"
        old.mkdir()
        (old / "draft.docx").write_bytes(b"keep")
        result = subprocess.run([sys.executable, "-B", str(Path(demo.__file__).resolve())],
                                cwd=self.base, capture_output=True, text=True, encoding="utf-8",
                                env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((old / "draft.docx").read_bytes(), b"keep")
        out = self.base / "competition-demo-2"
        self.assertTrue((out / "index.html").is_file())
        self.assertIn(str(out / "index.html"), result.stdout)
        self.assertIn("--offline --no-pdf", result.stdout)
        self.assertEqual(demo.new_folder(old).name, "competition-demo-3")

    def test_partial_directory_reports_missing_files_before_import(self):
        scripts = self.base / "partial" / "scripts"
        scripts.mkdir(parents=True)
        entry = scripts / "quickstart.py"
        shutil.copyfile(demo.__file__, entry)
        result = subprocess.run([sys.executable, "-B", str(entry)], cwd=self.base,
                                capture_output=True, text=True, encoding="utf-8",
                                env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=30)
        self.assertEqual(result.returncode, 2)
        self.assertIn("scripts/prepare_submission.py", result.stderr)
        self.assertIn("examples/engineering-job.json", result.stderr)
        self.assertIn(demo.RELEASES, result.stderr)
        self.assertNotIn("pip install", result.stderr)
        self.assertFalse((self.base / "competition-demo").exists())

    def test_cli_distinguishes_local_module_from_python_dependency(self):
        for name, pip in [("case_library", False), ("docx", True)]:
            with self.subTest(name=name), patch.object(sys, "argv", ["quickstart.py"]), \
                    patch.object(demo, "quickstart", side_effect=ModuleNotFoundError(name=name)), \
                    patch("sys.stderr", new_callable=io.StringIO) as error:
                with self.assertRaises(SystemExit) as stopped:
                    demo.main()
                self.assertEqual(stopped.exception.code, 2)
                self.assertEqual("pip install" in error.getvalue(), pip)
                self.assertIn(name, error.getvalue())

    @unittest.skipUnless(sys.platform == "win32", "Windows long script search path")
    def test_long_windows_path_finds_sibling_modules(self):
        install = self.base / ("catalog-" + "a" * 110) / ("version-" + "b" * 110) / "skill"
        scripts = install / "scripts"
        scripts.mkdir(parents=True)
        for src in (demo.ROOT / "scripts").glob("*.py"):
            shutil.copyfile(src, scripts / src.name)
        (install / "examples").mkdir()
        shutil.copyfile(demo.EXAMPLE, install / "examples" / demo.EXAMPLE.name)
        self.assertGreater(len(str(scripts / "quickstart.py")), 260)
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        for tool in ("prepare_submission.py", "case_library.py", "quickstart.py"):
            args = ["--help"] if tool != "quickstart.py" else ["--out", str(self.base / "demo")]
            result = subprocess.run([sys.executable, "-B", str(scripts / tool), *args],
                                    cwd=self.base, capture_output=True, text=True,
                                    encoding="utf-8", env=env, timeout=120)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.base / "demo" / "draft.docx").is_file())

    def test_inside_skill_uses_sibling_and_rejects_in_tree_output(self):
        fake = self.base / "skill"
        scripts = fake / "scripts"
        scripts.mkdir(parents=True)
        with patch.object(demo, "ROOT", fake), patch.object(Path, "cwd", return_value=scripts):
            self.assertEqual(demo.new_folder(None), self.base / "competition-demo")
            with self.assertRaisesRegex(ValueError, "--out"):
                demo.new_folder(fake / "examples" / "demo")
            self.assertFalse((fake / "examples").exists())

    def test_no_cjk_font_uses_english_figure_labels(self):
        with patch("generate_diagrams.configure_cjk_font"), \
                patch.dict("generate_diagrams.plt.rcParams", {"font.sans-serif": ["DejaVu Sans"]}):
            job, fallback = demo.demo_input(demo.EXAMPLE.read_bytes())
        self.assertTrue(fallback)
        diagram, = [b for b in job["project"]["blocks"] if b["type"] == "diagram"]
        for layer in diagram["spec"]["layers"]:
            self.assertTrue(layer["name"].isascii() and layer["desc"].isascii())


if __name__ == "__main__":
    unittest.main()
