"""Rights and interpretation boundaries for the offline illustration planner."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from figure_plan import plan, comparison, description
from figure_export import allocate
from original_graphics import validate, FigureError
from prepare_submission import plain_blocks


PLATE="缓冲垫从上到下依次为编织保护层、泡棉芯层和支撑底板。"
PHOTO="手持检测仪的顶部设探头，正面有显示屏和按键。"
LOAD="压缩试验时圆柱形试样放在上压板与下压板之间，设有力传感器。"
CHART="每天结余（元）：周一 = −14，周二 = 0，周三 = 20。"


def spec(*lines):
    blocks=[]
    for line in lines:
        if isinstance(line,str):
            blocks.extend(plain_blocks(line))
        else:
            blocks.append(line)
    return {"blocks":blocks}


def drawings(*lines,**opts):
    manuscript,_,_=plan(spec(*lines),**opts)
    return [b["spec"] for b in manuscript["blocks"] if b.get("type")=="diagram"]


class Interpretation(unittest.TestCase):
    def test_four_illustrations_in_reading_order_and_semantic_captions(self):
        data=spec("# 设备",PHOTO,"## 结构",PLATE,"## 实验",LOAD,"## 预算",CHART)
        before=deepcopy(data)
        result,added,notes=plan(data)
        self.assertEqual(data,before)
        self.assertEqual([a["kind"] for a in added],["equipment","cutaway","experiment","infographic"])
        self.assertEqual([a["after_block"] for a in added],[1,3,5,7])
        self.assertEqual(notes,[])
        figures=[b for b in result["blocks"] if b.get("type")=="diagram"]
        self.assertEqual([b["caption"].split("　")[0] for b in figures],["图 1","图 2","图 3","图 4"])
        self.assertIn("泡棉芯层",figures[1]["alt"])
        self.assertIn("−14",figures[3]["alt"])
        self.assertTrue(figures[2]["spec"]["round_sample"])
        self.assertTrue(figures[2]["spec"]["load_cell"])

    def test_reverse_layers_and_thickness_annotations(self):
        data=drawings("复合板由下至上依次为铝板（1 mm）、4 mm 泡棉和保护膜 0.5 mm。")[0]
        self.assertEqual([l["name"] for l in data["layers"]],["保护膜","泡棉","铝板"])
        self.assertEqual([l["detail"] for l in data["layers"]],["0.5 mm","4 mm","1 mm"])
        self.assertIn("0.5 mm",description(data))
        data=drawings("保温管从内向外是钢管、隔热层、外护管。")[0]
        self.assertEqual(data["model"],"tube")
        self.assertEqual(data["layers"][0]["name"],"外护管")
        self.assertFalse(drawings("保温管从上到下为外护管、芯层和内管。"))
        self.assertFalse(drawings("复合板从上到下为铝板或钢板、泡棉、保护膜。"))

    def test_english_phrases_with_comma_and_period(self):
        d=drawings("Sheet, from top to bottom: fabric, foam, and steel plate. Other components follow.")[0]
        self.assertEqual(d["language"],"en")
        self.assertEqual([x["name"] for x in d["layers"]],["fabric","foam","steel plate"])
        self.assertEqual(drawings("Three-point bending with a specimen on two supports.")[0]["model"],"bending")
        self.assertEqual(drawings("A drop-weight and sample are aligned on a base.")[0]["model"],"impact")
        self.assertTrue(drawings("An industrial camera with a lens, body and mount.")[0]["mount"])

    def test_neighbouring_descriptions_are_local_to_section(self):
        self.assertTrue(drawings("# 设备的显示屏装在哪里？","手持检测仪的正面装有显示屏。"))
        d=drawings("设计一台手持检测仪。","正面放置显示屏和操作按键。")[0]
        self.assertEqual(d["model"],"instrument")
        self.assertTrue(d["buttons"])
        self.assertFalse(d["probe"])
        self.assertFalse(drawings("手持检测仪。","## 另一件设备","正面放置显示屏。"))
        self.assertFalse(drawings({"type":"paragraph","text":"手持检测仪。","illustrate":False},"正面放置显示屏。"))
        self.assertFalse(drawings("往届竞品手持检测仪。","正面放置显示屏。"))

    def test_optional_modules_are_not_invented(self):
        basic=drawings("检测相机装在传送带上方。")[0]
        self.assertFalse(basic["lights"] or basic["parcel"] or basic["barcode"])
        full=drawings("检测相机装在输送带上方，设两侧补光，识别纸箱的条码。")[0]
        self.assertTrue(full["lights"] and full["parcel"] and full["barcode"])
        self.assertFalse(drawings("工业相机与传送带。"))
        self.assertFalse(drawings("手持检测仪的显示屏装在背面。"))
        self.assertFalse(drawings("复合板从上到下为铝板和芯层。另一块复合板从上到下为泡棉、纤维。"))
        self.assertFalse(drawings("相机可能在输送带上方，尚未确定。"))
        self.assertFalse(drawings("An industrial camera without a lens or housing."))
        self.assertFalse(drawings("两杯温水装测温探头，比较保温套效果。"))
        pair=drawings("比较两个容器中等量热水的变化，两杯均放置测温探头，仅给乙杯加装保温套。")[0]
        self.assertTrue(pair["jacket"] and pair["water"])
        self.assertEqual(len(pair["groups"]),2)

    def test_exclusions_privacy_evidence_and_disabled_sections(self):
        for heading in ("获奖证明","第三方检测报告","往届项目","实拍照片","产品实测","参考文献","Photos","Prior art","Certificates"):
            with self.subTest(heading):
                self.assertFalse(drawings("# "+heading,"## 内页",PHOTO))
        for prop in ({"purpose":"results"},{"fixed":True},{"project_only":True},{"illustrate":False}):
            self.assertFalse(drawings({"type":"heading1","text":"设备",**prop},"### 技术方案",PHOTO))
        for extra in ("https://one.example/","* 电子邮箱 team@example.com","学号 0012","<img>","该设备不采用探头。"):
            self.assertFalse(drawings(PHOTO+extra))
        self.assertFalse(drawings({"type":"paragraph","text":PHOTO,"visual":False}))
        self.assertFalse(drawings("> "+PHOTO))
        self.assertFalse(drawings("# 机密","## 设备",PHOTO,layout={"exclude":["机密"]}))
        self.assertEqual(len(drawings("# 原图",LOAD,"# 器材",PHOTO)),1)

    def test_manual_asset_and_local_project_photo_take_precedence(self):
        self.assertFalse(drawings(PHOTO,{"type":"figure","path":"keep-me.png"}))
        base=spec("# Camera","An industrial camera with a lens mounted on its housing.")
        row={"title":"Industrial camera lens","usage":"project","id":"ours","eligible":True,"role":"image",
             "path":str(ROOT/"unused.png"),"caption":"Our industrial camera","source":"Author",
             "width":2450,"height":1510}
        result,placed,originals,_=allocate(base,[row],{},{"max_figures":1})
        self.assertEqual([p["id"] for p in placed],["ours"])
        self.assertFalse(originals)
        self.assertFalse(result["auto_visuals"])
        _,placed,originals,_=allocate(base,[dict(row,usage="background")],{},{"max_figures":1})
        self.assertEqual(len(originals),1)
        self.assertFalse(placed)
        self.assertEqual(originals[0]["after_block"],1)

    def test_locked_print_and_budget_limits(self):
        for rules in ({"allow_generated":False},{"allow_images":False},{"locked_layout":True},
                      {"max_figures":0},{"min_ppi":600}):
            self.assertFalse(drawings(PHOTO,rules=rules))
        self.assertFalse(drawings(PHOTO,layout={"width_cm":8}))
        self.assertFalse(drawings(PHOTO,layout={"auto_visuals":False}))
        self.assertFalse(drawings(PHOTO,layout={"max_height_cm":4}))
        self.assertFalse(plan({**spec(PHOTO),"template_fill":{"mapping":"template.json"}})[1])
        result,added,_=plan({**spec("# 设备",PHOTO,"## 资金",CHART),
                              "cover":{"art":"relief"}},rules={"allow_depth":False,"monochrome":True})
        self.assertEqual(result["cover"]["art"],"none")
        self.assertEqual(result["theme"],"mono")
        self.assertEqual([a["model"] for a in added],["comparison"])
        self.assertFalse(plan({**spec(PHOTO),"max_image_px":1200})[1])
        _,added,_=plan(spec("# 预算",CHART,"# 设备",PHOTO),rules={"max_figures":1})
        self.assertEqual(added[0]["model"],"instrument")
        pair={"type":"figure_pair","items":[{},{}]}
        self.assertFalse(drawings(pair,"# 下一节",PHOTO,rules={"max_figures":2}))

    def test_technical_size_correction_keeps_both_images_and_source(self):
        from figure_export import _compact
        original=spec("# 结构",PLATE,"# 试验",LOAD)
        paper,_,records,_=allocate(original,[],{"width_cm":15.3},{})
        updated,rows=_compact(paper,[dict(row,included=True) for row in records],False)
        self.assertTrue(all(row["adjusted_for_pagination"] and row["width_cm"]>=13.8 for row in rows))
        self.assertGreater(rows[0]["effective_ppi"],records[0]["effective_ppi"])
        self.assertEqual([b["text"] for b in updated["blocks"] if "text" in b],
                         [b["text"] for b in original["blocks"]])
        self.assertEqual(len([b for b in updated["blocks"] if b.get("type")=="diagram"]),2)

    def test_manual_explicit_rule_conflict_fails_before_rendering(self):
        diagram={"type":"diagram","spec":{"kind":"experiment","model":"compression"}}
        for rules in ({"allow_images":False},{"allow_generated":False},{"allow_depth":False},{"max_figures":0}):
            with self.assertRaisesRegex(ValueError,"conflicts"):
                plan(spec(diagram),rules=rules)

    def test_explicit_requests_win_and_duplicate_models_are_not_repeated(self):
        control={"type":"paragraph","text":"器材","visual":{"kind":"experiment","model":"bending"},
                 "visual_caption":"两侧支承的位置。"}
        out,rows,_=plan(spec(PHOTO,control))
        self.assertEqual(rows[0]["model"],"bending")
        self.assertEqual(rows[0]["input"],"provided")
        self.assertIn("两侧支承的位置。",out["blocks"][-1]["caption"])
        _,rows,notes=plan(spec(PHOTO,"# 设备",PHOTO))
        self.assertEqual(len(rows),1)
        self.assertEqual(notes[0]["reason"],"duplicate")

    def test_chart_safety_zero_signs_ranges_and_units(self):
        d=drawings(CHART)[0]
        self.assertEqual(d["values"],["−14","0","20"])
        self.assertEqual(d["unit"],"元")
        table={"type":"table","headers":["窗口","等候时间（分钟）"],"rows":[["A","1"],["B","2"]]}
        self.assertEqual(drawings(table)[0]["values"],["1","2"])
        for edit in ({"comparable":False},{"headers":["窗口","耗时"]},{"headers":["窗口","编号（个）"]},
                     {"rows":[["A","1"],["合计","2"]]},{"rows":[["A","20%"],["B","2"]]},
                     {"rows":[["A","1-2"],["B","3"]]},{"rows":[["A","0"],["B","0"]]},
                     {"rows":[["A","1"],["A","2"]]},{"rows":[["学号","1"],["B","2"]]},
                     {"rows":[["A","1"],["B","—"]]}):
            self.assertFalse(drawings({**table,**edit}))
        self.assertFalse(comparison(dict(table,headers=["Group","Value (N)","Value (mm)"])))

    def test_paired_tables_require_the_same_quantity_and_unit(self):
        d=drawings((ROOT/"examples/queue-study.md").read_text(encoding="utf-8"))
        self.assertEqual([f["model"] for f in d],["sequence","paired"])
        self.assertEqual(d[1]["groups"],["调整前","调整后"])
        self.assertEqual(d[1]["second"],["4.0","6.0","5.5"])
        self.assertTrue(d[1]["illustrative"])
        table={"type":"table","headers":["A","Before time (s)","After time (s)"],"rows":[["one","10","9"],["two","4","5"]]}
        self.assertEqual(drawings(table)[0]["model"],"paired")
        for end in ("After score (s)","After time (min)","Other (s)"):
            self.assertFalse(drawings(dict(table,headers=["A",table["headers"][1],end])))
        with self.assertRaises(FigureError):
            validate({**d[1],"groups":["same","same"]})

    def test_incomplete_custom_recipe_excluded(self):
        _,added,notes=plan(spec({"type":"paragraph","text":"设备","visual":{"kind":"equipment","model":"unknown"}}))
        self.assertFalse(added)
        self.assertTrue(notes)

    def test_literal_code_or_quotes_do_not_request_diagrams(self):
        fence=chr(96)*3
        self.assertFalse(drawings(fence+"\n"+PHOTO+"\n"+fence))
        self.assertFalse(drawings("![image](https://a.invalid/file.png)"))
        self.assertFalse(drawings("无资料说明各层先后次序，暂不画图。"))
