"""Integrity checks for the public text-only edition. No visitors or third-party originals."""

from pathlib import Path
import re
import unittest

from tools.build_review_edition import bundle
from tools.build_trial import cases
from tools.english.build_en import projects, read_table
from tools.review.content import questions, table


class ReviewEditionTest(unittest.TestCase):
    def test_all_topics_and_pairs_have_consistent_sources(self):
        data = projects(list(cases()))
        files = bundle()
        index = files["references/topics.md"]
        ids = {g["id"] for g in data}
        subjects = list(table("subjects.txt", 5))
        self.assertEqual(len(ids), len(subjects))
        self.assertEqual(ids, {s[0] for s in subjects})
        self.assertEqual(ids, set(read_table("topics.txt", 4)))
        self.assertEqual(set(questions()), {g["method"] for g in data})
        for g in data:
            detail = files[f"references/{g['method']}.md"]
            self.assertEqual(index.count("#" + g["id"] + ")"), 1)
            self.assertEqual(detail.count("## " + g["id"] + "\n"), 1)
            block = detail.split("## " + g["id"] + "\n")[1].split("\n## ")[0]
            for d in g["docs"]:
                self.assertIn("(<" + d["url"] + ">)", block)
                self.assertIn("(<" + d["proof"] + ">)", block)
                self.assertIn("(" + d["key"] + ")", block)
            if g["legacy"]:
                self.assertIn("旧站", block)

    def test_self_contained_markdown(self):
        files = bundle()
        self.assertEqual(files["LICENSE"].strip(), (Path(__file__).parents[1]/"LICENSE").read_text().strip())
        citations = {r[k] for r in cases() for k in ["url", "proof_url", "page"] if r.get(k)}
        for path, content in files.items():
            self.assertTrue(path.endswith(".md") or path == "LICENSE")
            self.assertNotIn("](/", content)
            self.assertNotIn("![", content)
            for url in re.findall(r"\]\(<(.*?)>\)", content):
                self.assertIn(url, citations)
            for ref, anchor in re.findall(r"\]\(([^<)]+?\.md)(?:#([a-z0-9-]+))?\)", content):
                target = (Path(path).parent / ref).as_posix()
                self.assertIn(target, files)
                if anchor:
                    self.assertIn("\n## " + anchor + "\n", files[target])
