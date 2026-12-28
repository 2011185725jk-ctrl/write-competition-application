"""The offline exercise must stay useful without leaking a private draft."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

from docx import Document
from tools.brand import MARK
from tools.build_defense import render

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'defense'
NODE = shutil.which('node')


class StaticExercise(unittest.TestCase):
    def test_self_contained_page(self):
        raw = render(MARK)
        self.assertEqual(raw, (OUT / 'index.html').read_bytes().replace(b'\r\n', b'\n'))
        page = raw.decode()
        self.assertIn("connect-src 'none'", page)
        self.assertIn("form-action 'none'", page)
        for tag in ('script', 'style'):
            content, = re.findall(f'<{tag}>(.*?)</{tag}>', page, re.S)
            digest = b64encode(sha256(content.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{digest}'", page)
        for api in ('fetch(', 'localStorage', 'sessionStorage', 'XMLHttpRequest', 'sendBeacon',
                    'document.cookie', 'indexedDB', 'innerHTML', 'eval(', 'window.open('):
            self.assertNotIn(api, page)
        self.assertNotRegex(page, r'<script[^>]+src=')

    def test_bundle_contains_only_public_exercises(self):
        cards = {f'cards/{k}.png' for k in ('vision','model','survey','venture','design')}
        with ZipFile(OUT / 'practice.zip') as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(set(archive.namelist()), {'start.html','README.txt','LICENSE.txt'} | cards)
            self.assertEqual(archive.read('start.html'), render(MARK))
            for key in cards:
                self.assertEqual(archive.read(key), (OUT / key).read_bytes())


@unittest.skipUnless(NODE, 'requires Node 18 or later')
class Rehearsal(unittest.TestCase):
    def test_numbers_and_ambiguous_ranges(self):
        fixtures = {
            '召回率从 80% 提高到 95%，提升了 15%。': ['15 个百分点','18.75%'],
            '误差由12%降至9%': ['下降 3 个百分点','25%'],
            '通过率从０％升至８％': ['起点为 0','8 个百分点'],
            '得票数 38/40=100%。': ['95%','100%'],
            '本校收到 92 份有效问卷，其中 69 人支持。': ['69 ÷ 92','75%'],
            '结果落在80%至95%的区间。': [],
            '测算预计达到 80%，目前未实测。': [],
            '2026/12/28': [],
            '1/0=7%': [],
            '当前为80%，另一个指标为95%。': []
        }
        code = ("const d=require('./scripts/review/defense.js');"
                "console.log(JSON.stringify("+json.dumps(list(fixtures))+
                ".map(s=>d.analyze(s).rows.map(r=>r.fact).join(''))))")
        out = json.loads(subprocess.check_output([NODE,'-e',code],cwd=ROOT))
        for (text, expected), result in zip(fixtures.items(),out,strict=True):
            if not expected:
                self.assertEqual(result,'',text)
            for x in expected:
                self.assertIn(x,result,text)

    def test_direction_and_distinct_questions(self):
        code = ("const d=require('./scripts/review/defense.js'),assert=require('node:assert/strict');"
                "for (const x of Object.values(d.examples)) { const r=d.analyze(x.text);"
                "assert.equal(r.field,x.field);assert.equal(r.rows.length,3);"
                "assert.equal(new Set(r.rows.map(v=>v.name)).size,3);"
                "assert.equal(x.choices.length,3);assert.ok(x.choices[x.answer]);}"
                "assert.throws(()=>d.analyze(''));assert.throws(()=>d.analyze('a'.repeat(3001)));"
                "assert.throws(()=>d.analyze('q','__proto__'));"
                "assert.equal(d.analyze('q','design').field,'design');"
                "assert.ok(d.analyze('高温时间序列，随机划分训练集。').rows.some(r=>r.name==='时间顺序'))")
        subprocess.run([NODE,'-e',code],cwd=ROOT,check=True)

    def test_word_private_default_and_overwrite_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/'demo.txt'
            src.write_text('内测案例<甲>，准确率由74%上升到89%。',encoding='utf8')
            for i, extra in enumerate([[],['--omit-brief']]):
                dst=Path(tmp)/str(i)
                cmd=[NODE,'scripts/review.cjs','--defense','--brief',str(src),'--out',str(dst),*extra]
                result=subprocess.run(cmd,cwd=ROOT,capture_output=True,check=True)
                self.assertNotIn('内测案例'.encode(),result.stdout)
                doc=Document(dst/'defense.docx')
                self.assertEqual([len(t.rows)for t in doc.tables],[4,4])
                with ZipFile(dst/'defense.docx') as z:
                    xml=z.read('word/document.xml').decode()
                    self.assertEqual('内测案例&lt;甲&gt;' in xml,not extra)
                    self.assertEqual('89%' in xml,not extra)
                    self.assertNotIn('TargetMode="External"',z.read('word/_rels/document.xml.rels').decode())
                self.assertNotEqual(subprocess.run(cmd,cwd=ROOT,capture_output=True).returncode,0)
