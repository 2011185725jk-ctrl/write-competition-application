"""Offline checks for the award-list index. No live traffic or third-party binaries."""
from base64 import b64encode
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from zipfile import ZipFile
import json
import re
import shutil
import subprocess
import unittest

from docx import Document
from lxml import html

from tools.awards import build
from tools.brand import MARK
from tools.build_trial import cases


class Awards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = build.load_snapshot()
        cls.meta = build.catalog(cls.rows, list(cases()))
        cls.page = build.PAGE.read_text(encoding="utf8")

    def test_real_word_gallery(self):
        from tools.samples import OUT, SAMPLES, VERSION, render
        from PIL import Image
        gallery = (OUT / "index.html").read_text(encoding="utf8")
        self.assertEqual(gallery, render())
        self.assertIn(VERSION, (build.ROOT/"CHANGELOG.md").read_text(encoding="utf8"))
        doc=html.fromstring(gallery)
        self.assertEqual(len(doc.xpath('//section')),5)
        self.assertEqual(len(doc.xpath('//img')),7)
        for key, _, _, _, file, pages, *_ in SAMPLES:
            node=doc.get_element_by_id(key)
            self.assertEqual(len(node.xpath(".//img")),len(pages))
            href, = node.xpath('.//a[@class="download"]/@href')
            if key in ("scholar","business"):
                self.assertEqual(href,file+"-example.docx")
                word=Document(OUT/href)
                self.assertGreaterEqual(len(word.inline_shapes),3)
                self.assertEqual(word.tables[1].rows[2].cells[-1].text,"15.0%" if key=="scholar" else "0")
                self.assertFalse(any(rel.is_external for rel in word.part.rels.values()))
            else:
                self.assertEqual(href,build.REPO+"/releases/download/"+VERSION+"/"+file+"-example.docx")
            for path in node.xpath(".//img/@src"):
                with Image.open(OUT/path) as im:
                    self.assertGreaterEqual(im.width,1100)
                    self.assertAlmostEqual(im.width/im.height, .707, places=2)
                    im.verify()
        for tag in ("script","style"):
            block, = re.findall(f"<{tag}>(.*?)</{tag}>", gallery, re.S)
            self.assertIn(b64encode(sha256(block.encode()).digest()).decode(), gallery)

    def test_pinned_rows_and_minimum_fields(self):
        self.assertEqual(len(self.rows), 9183)
        self.assertEqual(len(set(tuple(r) for r in self.rows)), len(self.rows))
        self.assertEqual(len(self.meta["sources"]), 9)
        limits = {source[0]:source for source in build.SOURCES.values()}
        for code, page, award, institution, title, regional in self.rows:
            source = self.meta["sources"][code]
            self.assertTrue(1 <= page <= limits[code][4])
            self.assertIn(award, build.AWARDS)
            self.assertIn(regional, (0,1))
            self.assertEqual(build.checked(institution,125), institution)
            self.assertEqual(build.checked(title,250), title)
            self.assertIn(urlsplit(source["file"]).hostname,build.PUBLISHERS)
        totals=Counter(self.meta["sources"][x[0]]["series"] for x in self.rows)
        self.assertEqual(totals, {"国创赛":3368,"挑战杯 · 创业计划":1797,"挑战杯 · 学术科技":4018})

    def test_reject_unreviewed_or_sensitive_additions(self):
        with self.assertRaises(ValueError):
            build.catalog(self.rows + [self.rows[0]], list(cases()))
        for s in ["name@example.org","123456789000","a\nb","https://example.org","\u202etest"]:
            with self.assertRaises(ValueError):
                build.checked(s,80)
        self.assertNotIn("</script>",build.encoded({"field":"ab</script>"}))

    def test_only_identical_awards_link_to_profiles(self):
        refs = {r["key"]:r for r in cases()}
        self.assertEqual(len(self.meta["related"]),58)
        for i,key in self.meta["related"].items():
            row = self.rows[int(i)]
            src = self.meta["sources"][row[0]]
            feature = refs[key]
            self.assertEqual(feature["kind"],"showcase")
            self.assertEqual((src["name"],src["year"],row[2]), (feature["event"],feature["year"],feature["award"]))
            self.assertEqual(build.norm(row[3]),build.norm(feature["school"]))
            self.assertEqual(build.norm(row[4]),build.norm(feature["title"]))
        duplicate = [(r[0],r[1],r[2],self.meta["related"].get(str(i))) for i,r in enumerate(self.rows)
                     if r[4].startswith("启华科技")]
        self.assertEqual(duplicate, [("g25",42,"银奖",None),("s14",1,"金奖","cc-qh")])

    def test_reproducible_single_file_and_public_navigation(self):
        self.assertEqual(self.page,build.render(self.rows,list(cases()),MARK))
        doc = html.fromstring(self.page)
        self.assertEqual(len(doc.xpath('//@id')),len(set(doc.xpath('//@id'))))
        self.assertEqual(len(doc.xpath('//*[@id="sources"]//li/a')),9)
        self.assertFalse(doc.xpath('//script[@src]|//form|//iframe|//object|//base'))
        self.assertEqual(doc.xpath('//link[@rel="canonical"]/@href'), [build.BASE+'awards/'])
        for tag in ("script","style"):
            block, = re.findall(f"<{tag}>(.*?)</{tag}>", self.page, re.S)
            expected = b64encode(sha256(block.encode()).digest()).decode()
            self.assertIn(f"{tag}-src 'sha256-{expected}'",self.page)
            if tag == "script":
                self.assertNotRegex(block, r"\b(fetch|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|indexedDB|eval|innerHTML|document\.write)\b")
        for path in ("index.html","en/index.html","challenge-cup/index.html","innovation/index.html"):
            self.assertIn(build.BASE+"awards/",(build.ROOT/'docs'/path).read_text(encoding="utf8"))

    @unittest.skipUnless(shutil.which("node"),"Requires Node.js")
    def test_search_and_shared_word_sheet(self):
        program = r"""
        const assert=require('node:assert/strict'),fs=require('node:fs');
        const src=fs.readFileSync('docs/awards/index.html','utf8');
        const read=id=>JSON.parse(src.split('<script id="'+id+'" type="application/json">')[1].split('</script>')[0]);
        const idx=require('./tools/awards/lookup.js').init(read('roster'),read('info'));
        assert.equal(idx.search({}).length,9183);
        assert.equal(idx.search({linked:true}).length,58);
        assert.equal(idx.search({query:'北科大 爬壁'}).length,1);
        assert.equal(idx.search({query:'爬壁机器人',series:'国创赛'})[0].school,'北京科技大学');
        assert.equal(idx.search({query:'挑战杯',edition:'第十八届',award:'特等奖'}).length,117);
        assert.equal(idx.search({query:'中北大学 水凝胶'})[0].page,38);
        assert.equal(idx.search({query:'不存在的学校与题名'}).length,0);
        assert.equal(idx.search({query:'！！！'}).length,0);
        const pair=idx.search({query:'启华科技'});
        assert.deepEqual(pair.map(x=>x.award),['银奖','金奖']);
        const url=idx.share(pair);
        assert.equal(url.split('#')[1],'list1-g25-324.s14-8');
        assert.deepEqual(idx.readLink(new URL(url).hash),pair);
        assert.throws(()=>idx.share([]));
        assert.throws(()=>idx.share([pair[0],pair[0]]));
        assert.throws(()=>idx.share(idx.all.slice(0,9)));
        for(const bad of ['#list1-','#__proto__','#list1-g25-324.fake','#list1-g25-324.g25-324','#list1-'+('x'.repeat(600))]){
          assert.deepEqual(idx.readLink(bad),[]);
        }
        const word=require('./scripts/review/word.js');
        fs.writeFileSync(process.argv[1],word.buildAwards(pair,url));
        assert.throws(()=>word.buildAwards(pair,'file:///private'));
        assert.throws(()=>word.buildAwards([],url));
        assert.ok(idx.prompt(pair).includes('未找到原件'));
        """
        with TemporaryDirectory() as folder:
            path=Path(folder)/"awards.docx"
            subprocess.run(["node","-e",program,str(path)],cwd=build.ROOT,timeout=20,check=True)
            with ZipFile(path) as pkg:
                self.assertIsNone(pkg.testzip())
                self.assertEqual(len(pkg.namelist()),5)
            doc = Document(path)
            self.assertEqual(len(doc.tables),2)
            self.assertEqual(len(doc.tables[0].rows),3)
            names=[p.text for p in doc.paragraphs if '启华科技' in p.text]
            self.assertEqual(len(names),1)
            links=[rel.target_ref for rel in doc.part.rels.values() if rel.is_external]
            self.assertEqual(len(links),4)
            self.assertTrue(any(link.endswith("#page=42") for link in links))
            self.assertTrue(any(link.endswith("#page=1") for link in links))
            self.assertTrue(all(link.startswith("https://") for link in links))

    @unittest.skipUnless(shutil.which("node"), "Requires Node.js")
    def test_dense_award_rows_keep_labels_notes_and_all_links(self):
        """Lock the document structure of the long lists used in Word/WPS/PDF checks."""
        from docx.oxml.ns import qn
        program = r"""
        const fs = require('fs'), path = require('path');
        const src = fs.readFileSync('docs/awards/index.html','utf8');
        const read = id => JSON.parse(src.split('<script id="'+id+'" type="application/json">')[1].split('</script>')[0]);
        const index = require('./tools/awards/lookup.js').init(read('roster'), read('info'));
        const {buildAwards} = require('./scripts/review/word.js');
        const size = row => row.title.length + row.school.length;
        const largest = group => group.slice().sort((a,b) => size(b)-size(a)).slice(0,8);
        const sample = {
          long: largest(index.all),
          profiles: largest(index.all.filter(x => x.profile && x.series.includes('挑战杯'))),
          short: index.all.slice(0,2)
        };
        const expected = {};
        for (const [name,rows] of Object.entries(sample)) {
          expected[name] = rows.flatMap(r => [r.file,r.profile].filter(Boolean)).concat(index.share(rows));
          for (const style of ['scholar','technical','business','editorial','mono']) {
            fs.writeFileSync(path.join(process.argv[1],name+'-'+style+'.docx'),
                             buildAwards(rows,index.share(rows),style));
          }
        }
        fs.writeFileSync(path.join(process.argv[1],'expected.json'),JSON.stringify(expected));
        """
        with TemporaryDirectory() as folder:
            subprocess.run(["node", "-e", program, folder], cwd=build.ROOT, timeout=25, check=True)
            expected = json.loads((Path(folder) / "expected.json").read_text(encoding="utf8"))
            self.assertEqual(len(expected["long"]), 9)
            self.assertEqual(len(expected["profiles"]), 17)
            files = list(Path(folder).glob("*.docx"))
            self.assertEqual(len(files), 15)
            for path in files:
                with self.subTest(document=path.stem):
                    group = path.stem.split("-")[0]
                    doc = Document(path)
                    awards, notes = doc.tables
                    targets = [doc.part.rels[x.get(qn("r:id"))].target_ref
                               for x in doc.element.xpath(".//w:hyperlink")]
                    self.assertEqual(targets, expected[group])
                    if group == "short":
                        self.assertEqual(awards.columns[1].width.twips, 4600)
                        self.assertEqual(len(notes.rows), 3)
                        continue
                    self.assertEqual(len(awards.rows), 9)
                    self.assertEqual(len(notes.rows), 9)
                    self.assertEqual(awards.columns[1].width.twips, 5520)
                    if group == "profiles":
                        self.assertIn("挑战杯·", awards.cell(1, 0).text)
                    first = notes.cell(1, 0).paragraphs[0]
                    last = notes.cell(8, 0).paragraphs[0]
                    self.assertTrue(first.paragraph_format.keep_with_next)
                    self.assertIsNone(last.paragraph_format.keep_with_next)
