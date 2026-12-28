"""Exercise real pixels, saved recipes and short-page decisions without a network or Office."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document
from PIL import Image
import numpy as np
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from figure_export import allocate,fit_pages,materialize
from original_graphics import MODELS,draw,validate,FigureError,dimensions,generate,measurement,spread_leaders
from model_view import View
from figure_models import SCENES
from prepare_submission import run

SHEET={"kind":"cutaway","model":"laminate","language":"en","layers":["Fabric","Foam","Steel plate"]}
FLOW={"kind":"infographic","model":"sequence","language":"en","steps":["Label","Record time","Calculate","Verify"]}
PAIRED={"kind":"infographic","model":"paired","groups":["Before","After"],"language":"en","labels":["A","B","C"],
        "values":["1","−2","3"],"second":["3","−2","0"],"unit":"s"}
ENGINEERING=json.loads((ROOT/"examples/section-bearing.json").read_text(encoding="utf-8"))


class Graphics(unittest.TestCase):
    def setUp(self):
        work=TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root=Path(work.name)

    def test_all_presets_have_visible_geometry_and_visible_tags(self):
        for kind,models in MODELS.items():
            if kind=="infographic":
                continue
            for model in models:
                with self.subTest(model=model):
                    raw={"kind":kind,"model":model,"language":"en"}
                    if model=="assembly":
                        raw={**ENGINEERING,"kind":kind}
                    if model in ("laminate","tube"):
                        raw.update(layers=["Top","Middle","Bottom"])
                    s=validate(raw)
                    mesh=SCENES[model](s,"#214D8E")
                    view=View(mesh,mesh.eye,295,222,16)
                    self.assertGreater(np.count_nonzero(view.ids),1500)
                    if kind=="cutaway":
                        self.assertGreater(np.count_nonzero(view.section),50)
                    self.assertTrue(np.isfinite(view.normal).all())
                    for name in mesh.labels:
                        tags=[i for i,item in enumerate(mesh.parts,1) if item[-1]==name]
                        self.assertGreater(np.isin(view.ids,tags).sum(),0)

    def test_bad_recipes_abort_without_graphic(self):
        bad=[{**SHEET,"layers":["one"]},{**SHEET,"layers":["Steel","http://x.com"]},
             {**SHEET,"layers":[{"name":"A","path":"x.jpg"},"Foam"]},{**SHEET,"theme":"../blue"},
             {**SHEET,"layers":["Ok","A\u202e.png"]},{**SHEET,"accent":"url(secret)"},
             {**SHEET,"font_family":"C:/font.ttf"},{**SHEET,"layers":["A","team@college.edu"]},
             {**PAIRED,"second":[1,2]},{**PAIRED,"second":[1,"2%","3%"]},{**PAIRED,"unit":""},
             {**FLOW,"steps":["one","two"]},{**FLOW,"photo":"remote"},{**FLOW,"kind":[]},
             {"kind":"equipment","model":"instrument","probe":1},
             {**ENGINEERING,"view":[0,90]},{**ENGINEERING,"parts":[]}]
        for change in ({"at":[0,0,False]},{"shape":"mesh"},{"size":[1,1,0]},{"finish":"unrecognized"},
                       {"color":"red"},{"size":[1,1,1],"radius":9},{"notch":[999,0]},{"path":"local"}):
            s=deepcopy(ENGINEERING)
            s["parts"][0].update(change)
            bad.append(s)
        for change in ({"bore":38},{"axis":3},{"cut":"1"},{"size":[float("inf"),4]}):
            s=deepcopy(ENGINEERING)
            s["parts"][2].update(change)
            bad.append(s)
        for recipe in bad:
            with self.subTest(recipe=str(recipe)[:80]), self.assertRaises(FigureError):
                generate(recipe,self.root/"forbidden.png")
        self.assertFalse((self.root/"forbidden.png").exists())

    def test_printable_deterministic_raster_and_independent_replay(self):
        spec={"document_style":"technical","blocks":[{"type":"paragraph","text":"Structure","visual":SHEET}]}
        result,_,rows,notes=allocate(spec,[],{},{"min_ppi":300})
        with patch("socket.socket.connect",side_effect=AssertionError("No network")):
            saved=materialize(result,rows,notes,self.root)
            self.assertEqual(len(saved),1)
            item=saved[0]
            png=(self.root/item["path"]).read_bytes()
            self.assertEqual(item["sha256"],sha256(png).hexdigest())
            raw=(self.root/item["recipe"]).read_bytes()
            self.assertEqual(item["recipe_sha256"],sha256(raw).hexdigest())
            self.assertEqual(item["width"],2400)
            self.assertGreaterEqual(item["effective_ppi"],300)
            with Image.open(self.root/item["path"]) as img:
                self.assertTrue(350<img.info["dpi"][0]<370)
                self.assertGreater(np.std(np.asarray(img)),28)
            parsed=json.loads(raw)
            generate(parsed,self.root/"again.png",parsed["theme"])
            self.assertEqual((self.root/"again.png").read_bytes(),png)

    def test_monochrome_signed_nested_marks_and_icon_flow(self):
        for spec in [FLOW,PAIRED,{**FLOW,"steps":["One","Two","Three"]},
                     {"kind":"infographic","model":"comparison","title":"Balance","language":"en","unit":"USD",
                      "labels":["Loss","Zero","Gain"],"values":["−12.5","0","1,024.25"],"basis":"Example only"}]:
            doc=draw(spec,"mono")
            self.assertEqual(doc.mode,"L")
            self.assertEqual(doc.size,dimensions(spec))
            self.assertGreater(np.std(np.asarray(doc)),10)
        self.assertEqual(measurement("−1,230.50"),-1230.5)
        for bad in (True,"3 to 5","3−4","None",float("nan"),"1,2","1.2%*","inf","12.3V"):
            with self.assertRaises(FigureError):
                measurement(bad)

    def test_leader_rows_are_distinct_or_rejected(self):
        hints=[]
        for j in range(4):
            scores=(np.arange(900)-400.)**2
            hints.append((400,40*j,"label","",str(j),scores,np.full(900,40*j)))
        rows=[h[0] for h in spread_leaders(hints)]
        self.assertTrue(all(b-a>=80 for a,b in zip(rows,rows[1:])))
        for h in hints:
            h[5][:]=np.inf
            h[5][500]=0
        with self.assertRaises(FigureError):
            spread_leaders(hints)

    def test_shape_specific_options_change_the_model(self):
        plain={"kind":"equipment","model":"conveyor"}
        rich={**plain,"lights":True,"parcel":True,"barcode":True}
        a,b=[SCENES["conveyor"](validate(p),"#124554") for p in [plain,rich]]
        self.assertGreater(len(b.parts),len(a.parts))
        self.assertNotIn("object",a.labels)
        self.assertIn("object",b.labels)
        self.assertIn("light",b.labels)

    def test_simple_text_production_with_and_without_drawings(self):
        source=self.root/"notes.md"
        source.write_text("# Study\nSynthetic data\n## Wait\n| Place | Before time (s) | After time (s) |\n"
                          "| --- | --- | --- |\n| Desk A | 24 | 25 |\n| Desk B | 18 | 19 |\n",encoding="utf-8")
        with patch("acquire_materials.fetch_bytes",side_effect=AssertionError("network")):
            report=run(source,self.root/"draft",render=False)
            other=run(source,self.root/"plain",render=False,no_auto_visuals=True)
        self.assertEqual([r["model"] for r in report["generated_visuals"]],["paired"])
        self.assertEqual(other["generated_visuals"],[])
        self.assertEqual(len(Document(self.root/"draft/draft.docx").tables),1)
        self.assertIn("01-infographic.json",(self.root/"draft/index.html").read_text(encoding="utf-8"))
        with ZipFile(self.root/"draft/draft.docx") as z:
            xml=z.read("word/document.xml").decode()
            self.assertIn("Desk A / 24 / 25",xml)
            self.assertNotIn("file://",xml)
        with self.assertRaises(ValueError):
            run(source,self.root/"draft",render=False)

    def test_actual_proof_selection_keeps_text_and_renumbers_figures(self):
        manuscript={"blocks":[{"text":"A","type":"paragraph","visual":FLOW},
                              {"type":"heading2","text":"B"},{"text":"Keep me","type":"paragraph","visual":PAIRED}]}
        def build(spec,target,root):
            text=[b["text"] for b in spec["blocks"] if "text" in b]
            self.assertIn("Keep me",text)
            target.write_text(str(sum(b["type"]=="figure" for b in spec["blocks"])),encoding="utf-8")
        def export(source,target):
            with pymupdf.open() as doc:
                p=doc.new_page()
                p.insert_text((60,440),"Test")
                if source.read_text()=="2":
                    doc.new_page().insert_text((60,72),"Short ending")
                doc.save(target)
            return True
        for limit in (None,1):
            result,_,rows,_=allocate(manuscript,[],{}, {})
            for row in rows:
                row.update(input="inferred",path="example.png",included=True)
            notes,done=fit_pages(result,rows,self.root,limit,build,export)
            self.assertTrue(done)
            self.assertEqual(notes[0]["reason"],"page_limit" if limit else "short_tail")
            self.assertEqual([r["included"] for r in rows],[False,True])
            self.assertTrue(rows[1]["title"].startswith("Figure 1"))
            self.assertEqual((self.root/"draft.docx").read_text(),"1")
            with pymupdf.open(self.root/"draft.pdf") as doc:
                self.assertEqual(len(doc),1)
        self.assertEqual(fit_pages(result,[dict(rows[1],input="provided")],self.root,1,build,export),([],False))
