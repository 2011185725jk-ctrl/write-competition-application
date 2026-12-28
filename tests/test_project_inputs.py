"""Real files in temporary folders. Network and Office calls are replaced by test doubles."""
from contextlib import redirect_stdout
from email.message import Message
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

from docx import Document
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from job_paths import JobPaths
import competition_sources as sources
import material_download as dl
import prepare_submission as app
import render_pdf_preview as preview
from acquire_materials import get_bytes


class Folders(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.job = Path(tmp.name).resolve() / "job"
        self.other = self.job.parent / "photos"
        self.job.mkdir()
        self.other.mkdir()
        (self.other / "a.md").write_text("a local chapter", encoding="utf-8")
        self.scope = JobPaths(self.job)

    def test_only_the_caller_can_select_extra_folders(self):
        data = {"project": "../photos/a.md", "input_dirs": [str(self.other)], "case_library": False}
        path = self.job / "job.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        out = self.job / "result"
        with self.assertRaisesRegex(ValueError, "input-dir"):
            app.run(path, out, offline=True, render=False, materials_only=True)
        self.assertFalse(out.exists())
        report = app.run(path, out, offline=True, render=False, materials_only=True,
                         input_dirs=[self.other])
        self.assertTrue((out / "manifest.json").is_file())
        self.assertEqual(report["files"], [])

    def test_nested_figures_and_both_types_of_materials(self):
        for kind in ("figure", "figure_pair"):
            row = {"type": kind, "path": "../photos/a.md"}
            if kind == "figure_pair":
                row["items"] = [{"path": row.pop("path")}]
            with self.assertRaisesRegex(ValueError, "input-dir"):
                app.project_spec({"project": {"blocks": [row]}}, self.job)
        with self.assertRaisesRegex(ValueError, "input-dir"):
            get_bytes({"path": str(self.other / "a.md")}, set(), self.job)
        scope = JobPaths(self.job, [self.other])
        self.assertEqual(get_bytes({"path": "../photos/a.md"}, set(), scope)[0], b"a local chapter")
        spec = {"blocks": [{"type": "figure", "path": "a.md"}]}
        (self.other / "project.json").write_text(json.dumps(spec), encoding="utf-8")
        result = app.project_spec({"project": "../photos/project.json"}, scope)
        self.assertEqual(Path(result["blocks"][0]["path"]), self.other / "a.md")

    def test_catalogs_do_not_expand_scope(self):
        path = self.job / "job.json"
        path.write_text(json.dumps({"catalogs": ["../photos/a.md"], "max_images": 1}), encoding="utf-8")
        report = app.run(path, self.job / "result", offline=True, render=False, materials_only=True)
        self.assertIn("catalog", [x.get("stage") for x in report["issues"]])
        self.assertNotIn("a local chapter", json.dumps(report))

    def test_read_grant_is_not_a_case_library_grant(self):
        scope = JobPaths(self.job, [self.other])
        self.assertEqual(scope.library("case-library"), self.job / "case-library")
        with self.assertRaisesRegex(ValueError, "library-dir"):
            scope.library("../photos")
        shared = self.job.parent / "shared"
        self.assertEqual(JobPaths(self.job, library_dir=shared).library("../photos"), shared)
        self.assertFalse(shared.exists())

    def test_links_are_resolved_before_reading(self):
        with patch.object(Path, "resolve", return_value=self.other / "a.md"):
            with self.assertRaisesRegex(ValueError, "input-dir"):
                self.scope.input("local-link.md")

    def test_nonlocal_inputs_rejected_before_path_resolution(self):
        for name in ("//server/dir/name.png", r"\\server\dir\name", "https://example.org/a", "a.txt:other"):
            with self.subTest(name=name), patch.object(Path, "resolve") as resolve:
                with self.assertRaises(ValueError):
                    self.scope.input(name)
                resolve.assert_not_called()


class Organizer(unittest.TestCase):
    def test_offline_pdf_preserves_page_count_and_provenance(self):
        with tempfile.TemporaryDirectory() as folder:
            pdf = Path(folder) / "copy.pdf"
            out = Path(folder) / "page.json"
            with pymupdf.open() as doc:
                doc.new_page()
                doc.new_page()
                doc.save(pdf)
            url = "https://contest.example/entries.pdf"
            args = ["competition_sources.py", "--page", url, "--saved-pdf", str(pdf), "--out", str(out)]
            with patch.object(sys, "argv", args), patch.object(sources, "fetch_response") as net, \
                    redirect_stdout(StringIO()):
                self.assertEqual(sources.main(), 0)
                net.assert_not_called()
            row = json.loads(out.read_text("utf-8"))["candidates"][0]
            self.assertEqual((row["access"], row["pages"], row["page"]), ("saved_pdf", 2, url))
            self.assertEqual(row["source_check"], "user_supplied_url_not_fetched")
            self.assertEqual(row["review"], "pending")
            with self.assertRaises(ValueError):
                sources.inspect_pdf(b"Not a PDF", url)

    def test_follow_same_host_only_and_honor_charset(self):
        def response(data, status, location=None):
            conn = MagicMock()
            reply = conn.getresponse.return_value.__enter__.return_value
            reply.status = status
            reply.read1.side_effect = BytesIO(data).read1
            reply.headers = Message()
            reply.headers["Content-Type"] = "text/html;charset=utf-8"
            if location:
                reply.headers["Location"] = location
            reply.getheader.side_effect = reply.headers.get
            return conn
        url = "https://contest.example/awards/"
        first = response(b"", 302, "/entries/")
        second = response('<title>历年作品</title><a href="x.pdf">原件</a>'.encode(), 200)
        with patch.object(dl, "_connection", side_effect=[first, second]) as connect:
            rows = sources.inspect_page(url)
            self.assertEqual(rows[0]["title"], "历年作品")
            self.assertEqual(rows[1]["page"], "https://contest.example/entries/x.pdf")
            self.assertEqual(connect.call_count, 2)
            self.assertTrue(connect.call_args.kwargs["organizer_hosts"])
        for location in ("https://another.example/file", "http://contest.example/awards/"):
            with self.subTest(location=location), patch.object(
                    dl, "_connection", return_value=response(b"", 302, location)) as connect:
                with self.assertRaises(ValueError):
                    sources.inspect_page(url)
                self.assertEqual(connect.call_count, 1)

    def test_connection_keeps_origin_name_and_requested_public_address(self):
        host = "contest.example"
        with patch.object(dl, "_route", return_value=(None, "8.8.8.8")), \
                patch.object(dl.socket, "create_connection") as dial, \
                patch.object(dl.ssl, "create_default_context") as tls:
            conn = dl._connection(host, time.monotonic() + 10, organizer_hosts=set())
            self.assertEqual(dial.call_args.args[0], ("8.8.8.8", 443))
            self.assertEqual(tls.return_value.wrap_socket.call_args.kwargs["server_hostname"], host)
            self.assertEqual(conn.host, host)
            conn.close()

    def test_configured_proxy_for_organizers(self):
        proxy = dl.urlsplit("http://localhost:8080")
        with patch.object(dl, "_route", return_value=(proxy, "8.8.8.8")), \
                patch.object(dl.http.client, "HTTPConnection") as tunnel, \
                patch.object(dl.ssl, "create_default_context") as tls:
            conn = dl._connection("event.example", time.monotonic() + 10, organizer_hosts=set())
            tunnel.return_value.set_tunnel.assert_called_once_with("8.8.8.8", 443)
            self.assertEqual(tls.return_value.wrap_socket.call_args.kwargs["server_hostname"], "event.example")
            conn.close()
        with patch.object(dl, "_route", return_value=(proxy, "198.18.0.3")), \
                patch.object(dl.http.client, "HTTPSConnection") as connection:
            with self.assertRaisesRegex(ValueError, "known organizer"):
                dl._connection("event.example", time.monotonic() + 10, organizer_hosts=set())
            connection.assert_not_called()
            dl._connection("event.example", time.monotonic() + 10, organizer_hosts={"event.example"})
            connection.return_value.set_tunnel.assert_called_once_with("event.example", 443)


class Preview(unittest.TestCase):
    def test_only_open_checked_docx(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "copy.docx"
            f.write_bytes(b"damaged document")
            with patch.object(preview.shutil, "which", return_value="example"), \
                    patch.object(preview.subprocess, "run") as process:
                with self.assertRaises(ValueError):
                    preview.export_with_libreoffice(f, f.with_suffix(".pdf"))
                process.assert_not_called()
            Document().save(f)
            dl.check_preview_input(f)


if __name__ == "__main__":
    unittest.main()
