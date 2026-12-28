"""Decide where an original concept drawing explains an actual passage.

Pure planning step. No web requests, filenames, case-library content or generated
numbers. Handles short structured Chinese and English descriptions. Ambiguous
or unsupported equipment stays in the text for review.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import math
import re

from auto_illustrate import HEADINGS, fold, positive, strings
from original_graphics import FigureError, KINDS, dimensions, measurement, validate, words


MATERIAL = r"板|垫|层|膜|壳|管|芯|片|涂料|织物|面料|胶|棉|泡沫|纤维|金属|铝|钢|铜|树脂|steel|film|cover|sheet|coating|rubber|foam|layer|plate|shell|wall|laminate|pad"
ORDER = re.compile(
    r"(?:从|由|自)?(上到下|上至下|上而下|上向下|下到上|下至上|下而上|下向上|"
    r"外到内|外向内|外至内|外而内|内到外|内向外|内至外|内而外|表及里|"
    r"(?:from\s+)?(?:outside to inside|inside to outside|top to bottom|bottom to top|outer to inner|inner to outer))"
    r"\s*(?:[，,]\s*)?(?:的)?(?:各层|的层序|层序|结构|材料|排列|layers?)?\s*"
    r"(?:依次|分别|顺序|按顺序)?\s*(?:设置|布置|铺设|采用|包括|排列为|分为|是|为|are|is)?\s*[:：]?\s*"
    r"([^。！？;；\n]+)",re.I)
NOCONFIRM=re.compile(r"未(?:经确认|确认|安装|采用|配置|设置|确定|说明)|尚不|待定|待确认|待核|未定|"
                     r"不含|不设|取消|去掉|拆除|不采用|不使用|没有|无须|不包括|暂无|仅供参考|未知|"
                     r"无法确定|不包含|不安装|不配备|缺少|不确定|备选|二选一|尚未|可能|未配|未装|不带|并非|暂不|不需要|[？?]|\b(?:without|removed?|not|missing|unknown|unconfirmed|either|or|no|possibly|unclear)\b",re.I)
EVIDENCE=re.compile(r"原始凭证|实拍|照片|实测|证明材料|证书|获奖|已验证|签约|测试结果|实验结果|检测报告|成果展示|"
                    r"团队合照|样机照|第三方|他人作品|参考文献|参考案例|往届|竞品|专利附图|原图|转载|版权所有|文献插图|"
                    r"\b(?:evidence|photographs?|photos?|measured results?|awards?|certificates?|references?|prior art|copyright|third.party|patent drawing)\b",re.I)
PRIVATE=re.compile(r"https?://|www\.|[@＠]|身份证|联系方式|学号|手机号|\d{11,}|<[^>]+>",re.I)
SPLIT=re.compile(r"\s*(?:、|，|,|\s+and\s+|以及|→|->|⇒)\s*",re.I)
ARROW=re.compile(r"\s*(?:→|->|⇒)\s*")
FIGS={"diagram","figure_pair","figure"}
METRIC=re.compile(r"(.+?)\s*[(（]([^()（）]{1,16})[)）]$")
EQUIPMENT=r"检测仪|监测仪|记录仪|采集器|测量仪|测温仪|测量终端|手持终端|检测终端|\b(?:monitor|meter|instrument|logger|recorder|detector)\b"
MACHINE=r"相机|摄像头|摄像机|camera"
PROBE=r"测温探头|温度探头|温度传感器|温度计|热电偶|temperature probe|thermometer|thermocouple"
HINT=r"剖面|截面|管壁|层序|实验布置|试验布置|设备外观|实验场景|cutaway|cross.section|test setup|device render"


def includes(text,pattern):
    return bool(re.search(pattern,text,re.I))


def layer_detail(value):
    # Keep a supplied thickness as printed. Geometry is deliberately not metrology.
    d=r"(?:\d{1,4}(?:\.\d{1,5})?\s*(?:mm|cm|μm|µm|nm|毫米|厘米|微米|纳米))"
    m=re.fullmatch(r"(.+?)\s*[（(]\s*("+d+r")\s*[)）]",value,re.I)
    if m:
        return {"name":m[1].strip(),"detail":m[2]}
    m=re.fullmatch("("+d+r")\s*(.+)",value,re.I)
    if m:
        return {"name":m[2].strip(),"detail":m[1]}
    m=re.fullmatch(r"(.+?)\s+("+d+")",value,re.I)
    if m:
        return {"name":m[1].strip(),"detail":m[2]}
    return {"name":value}


def ordered_layers(text):
    match=ORDER.search(text)
    if not match:
        return
    order,body=match.groups()
    body=re.split(r"\.\s",body,maxsplit=1)[0].strip(" .，,")
    body=re.sub(r",\s*and\s+",", ",body,flags=re.I)
    names=[s.strip() for s in SPLIT.split(body) if s.strip()]
    if len(names)==1:
        names=re.split(r"\s+(?:/|>)\s+",body)
    if 2<=len(names)<6 and not names[-1].isascii():
        tail=re.split(r"(?:和|与|及)(?![其此])",names[-1])
        if len(tail)==2 and all(includes(t,MATERIAL) for t in tail):
            names=names[:-1]+tail
    layers=[layer_detail(s) for s in names]
    if (not 2<=len(names)<=6 or not includes(text,MATERIAL)
            or any(len(s)>(25 if s.isascii() else 12) or includes(s,r"等$|用于|分别|通过|[()（）/]|[是为有]\S{4,}|\bor\b|或|另有|^(?:沿|再|而|其|可|用|以|并|其中)") for s in [l["name"] for l in layers])):
        return
    if includes(order,r"^下|^内|bottom to top|inside to outside|inner to outer"):
        layers.reverse()
    pipe=includes(text,r"管材|管道|管路|管壁|圆管|管壳|保温管|管层|内管|外管|套管|管线|\b(?:tube|pipe|tubing|pipeline)\b")
    if pipe and includes(order,r"^上|^下|top|bottom"):
        return
    if not pipe and not includes(text,r"板|垫|薄膜|片|织物|涂层|夹层|面层|复合层|复合材料|层压|laminate|pad|sheet|plate|panel|film|fabric"):
        return
    return {"kind":"cutaway","model":"tube" if pipe else "laminate","layers":layers}


def flow(text):
    for line in re.split(r"[。\n;；！？]",text):
        if len(ARROW.findall(line))<2:
            continue
        fields=re.split(r"[：:]",line)
        tail=fields[-1].strip(" .")
        steps=ARROW.split(tail)
        if 3<=len(steps)<=5 and all(s and len(s)<=(19 if s.isascii() else 8) for s in steps):
            result={"kind":"infographic","model":"sequence","steps":steps}
            if len(fields)==2 and 1<len(fields[0].strip())<=19:
                result["title"]=fields[0].strip()
            return result


def comparison(block):
    """Require an explicit category series with a unit, never infer values from prose."""
    if block.get("comparable") is False:
        return
    rows=block.get("rows",[])
    heads=block.get("headers",[])
    if len(heads)==3 and "chart_column" not in block:
        columns=[METRIC.fullmatch(str(h).strip()) for h in heads[1:]]
        if not all(columns) or columns[0][2]!=columns[1][2]:
            return
        names=[m[1].strip() for m in columns]
        # Only pair the very same measurement. A shared unit alone is not enough.
        metric=None
        for left,right in [("调整前","调整后"),("优化前","优化后"),("改造前","改造后"),
                           ("试点前","试点后"),("之前","之后"),("Before","After"),("before","after")]:
            if names[0].startswith(left) and names[1].startswith(right):
                titles=[name[len(word):].strip(" ·:：") for name,word in zip(names,[left,right])]
                if titles[0] and titles[0]==titles[1]:
                    metric=titles[0]
                    groups=[left,right]
                    break
        if not metric:
            return
        data=comparison({**block,"chart_column":1})
        if not data:
            return
        data.update(model="paired",title=metric,groups=groups,second=[str(row[2]).strip() for row in rows])
        return data
    col=block.get("chart_column",1)
    if len(heads)!=2 and "chart_column" not in block:
        return
    if not (type(col) is int and 1<=col<len(heads) and 2<=len(rows)<=7):
        return
    if any(len(row)!=len(heads) or includes(str(row[0]),r"总计|小计|合计|\btotal\b") for row in rows):
        return
    axis=str(heads[0]).strip()
    header=str(heads[col]).strip()
    unit=METRIC.fullmatch(header)
    values=[str(row[col]).strip() for row in rows]
    if not unit and not all(v.endswith(("%","％")) for v in values):
        return
    title,units=unit.groups() if unit else (header,"%")
    if not axis or includes(header,r"编号|序号|日期|编码|identifier|code|\bid\b"):
        return
    labels=[str(row[0]).strip() for row in rows]
    result={"kind":"infographic","model":"comparison","title":title.strip(),
            "unit":units,"labels":labels,"values":values,"basis":axis}
    if block.get("chart_basis"):
        result["basis"]=block["chart_basis"]
    for num in values:
        measurement(num)
    return result


def line_series(line):
    """Accept e.g. '日结余（元）：周一 = −10，周二 = 0，周三 = 15'."""
    match=re.fullmatch(r"([^：:]{1,55})[：:](.+)",line.strip(" 。."))
    if not match or not METRIC.fullmatch(match[1]):
        return
    fields=re.split(r"\s*(?:，|、|；|;|,\s+)\s*",match[2])
    if not 2<=len(fields)<=7 or not all(re.fullmatch(r"[^=＝]+[=＝][^=＝]+",f) for f in fields):
        return
    rows=[re.split("[=＝]",f) for f in fields]
    data=comparison({"headers":["group",match[1]],"rows":rows})
    if data:
        data.pop("basis")
    return data


def scene(text, en):
    """Model only concrete configurations. Body fittings are illustrative, not a bill of materials."""
    def has(pattern):
        return includes(text,pattern)

    if has(r"压缩|受压|三点弯曲|三点弯折|落锤|compression|three.point bend|drop.weight"):
        sample=has(r"试样|试件|样品|样块|缓冲垫|样板|specimen|sample|test piece")
        model=None
        if sample and has(r"落锤|drop.weight") and has(r"支承台|支撑台|底座|承台|基座|\bbase\b|anvil"):
            model="impact"
        elif sample and has(r"三点弯[曲折]|three.point bend") and has(r"支点|支座|支承|support"):
            model="bending"
        elif sample and (has(r"上下压板|上、下压板|两块压板|两压板|between (?:two |the )?platens")
                         or (has(r"上压板|upper platen") and has(r"下压板|lower platen"))):
            model="compression"
        if model:
            data={"kind":"experiment","model":model}
            if model!="impact":
                data["load_cell"]=has(r"力传感器|测力计|load cell|force sensor")
            if model!="bending":
                data["round_sample"]=has(r"圆形试样|圆柱试件|圆柱形试样|cylindrical sample|round specimen")
            return data
    if (has(PROBE) and has(r"(?:两|双|2).{0,7}(?:容器|杯)|two .{0,22}(?:beakers?|cups?|vessels?)")
            and has(r"对照|比较|对比|比较组|compar|control")):
        jacket=has(r"保温套|隔热套|insulating sleeve|insulation jacket")
        # Distinguish the two vessels only if the text specifies a single jacket.
        if jacket and not has(r"仅.{0,5}(?:乙|右|一|B)|只给.{0,5}(?:乙|右|一|B)|另一.{0,6}(?:保温套|隔热套)|only (?:the )?(?:second|right|one|B)\b"):
            return
        result={"kind":"experiment","model":"thermal","water":has(r"热水|冷水|温水|清水|等量的?水|\bwater\b"),"jacket":jacket}
        if jacket:
            result["groups"]=["Without sleeve","With sleeve"] if en else ["未加保温套","加装保温套"]
        return result
    if has(MACHINE) and has(r"传送带|输送带|流水线|conveyor"):
        if not has(r"上方|顶部|顶置|俯拍|正上|overhead|above|over the conveyor"):
            return
        return {"kind":"equipment","model":"conveyor",
                "lights":has(r"两侧补光|侧向补光|两侧.{0,8}灯|双侧灯|side lights?|side lighting"),
                "parcel":has(r"纸箱|包裹|快递箱|纸盒|包裹箱|parcel|cardboard box|carton"),
                "barcode":has(r"条码|条形码|bar\s?code")}
    if has(EQUIPMENT) and has(r"屏幕|显示屏|液晶屏|显示窗|display|screen"):
        if has(r"背面.{0,6}(?:屏|按键)|(?:屏幕|显示屏|按键).{0,6}(?:背面|侧面)|侧面.{0,6}按键|(?:rear|side).{0,9}(?:display|screen|buttons?)"):
            return
        return {"kind":"equipment","model":"instrument","buttons":has(r"按钮|按键|button|keypad"),
                "probe":has(r"顶.{0,8}探头|探头.{0,6}顶|top.{0,14}probe|probe.{0,16}top")}
    if has(r"工业相机|检测相机|industrial camera|inspection camera") and has(r"镜头|lens") and has(r"机身|机壳|外壳|外观|机体|body|housing|casing"):
        return {"kind":"equipment","model":"camera",
                "mount":has(r"底座|固定座|安装座|mount|base plate")}


def candidates(block,heading,en):
    """A recipe supplied by the agent is trusted project input, never downloaded data."""
    kind=block.get("type","paragraph")
    data=block.get("visual")
    if isinstance(data,dict):
        return data
    if kind=="table":
        return comparison(block)
    if kind!="paragraph":
        return
    body=block.get("text","").strip()
    if not body or len(body)>2200:
        return
    text=heading.rstrip(" ？?")+"。"+body.replace("**","")
    if NOCONFIRM.search(text):
        return
    if len(ORDER.findall(text))>1:
        return
    if ORDER.search(text):
        return ordered_layers(text)
    sequence=flow(body)
    if sequence:
        return sequence
    return line_series(body) or scene(text,en)


def caption(s):
    en=s["language"]=="en"
    m=s["model"]
    if m in ("comparison","paired"):
        def reading(v):
            if v.endswith(("%","％")):
                return v
            separator="" if s["unit"] in ("%","％") else " "
            return v+separator+s["unit"]
        if m=="comparison":
            values=list(map(measurement,s["values"]))
            order=sorted(range(len(values)),key=values.__getitem__)
            picked=[order[0],order[-1]] if len(values)>2 else [0,1]
            if 0 in values and min(values)<0<max(values):
                pos=values.index(0)
                line=(f'{s["labels"][pos]} is at zero on the {s["title"]} scale.' if en else
                      f'{s["labels"][pos]}时，{s["title"]}为 {reading(s["values"][pos])}。')
            else:
                a,b=(f'{s["labels"][i]} {reading(s["values"][i])}' for i in picked)
                line=(f'{s["title"]} · {a} and {b}.' if en else f'{s["title"]}对照，{a}，{b}。')
        else:
            # Keep a concrete observation. Avoid implying that the change was caused by an intervention.
            same=[i for i,(a,b) in enumerate(zip(s["values"],s["second"])) if measurement(a)==measurement(b)]
            i=same[0] if same else 0
            group=s["labels"][i]
            x,y=reading(s["values"][i]),reading(s["second"][i])
            if same:
                line=(f'{group} has the same value in both columns ({x}).' if en else
                      f'{group}的{s["title"]}两次均为 {x}，两个标记在同一刻度上。')
            else:
                line=(f'{group} · {s["groups"][0]} {x}, {s["groups"][1]} {y}.' if en else
                      f'{group}的{s["title"]}，{s["groups"][0]}为 {x}，{s["groups"][1]}为 {y}。')
        if len(line)<=(105 if en else 58):
            return line
    if m=="thermal" and s.get("jacket"):
        return ("Both probes are shown at the same height. Only the right vessel has a sleeve." if en else
                "两支探头位于同一高度，只有右侧容器加装了保温套。")
    if m=="tube":
        outer,inner=s["layers"][0]["name"],s["layers"][-1]["name"]
        return (f"Quarter cut from {outer} to {inner}. Thicknesses are illustrative." if en else
                f"从{outer}到{inner}，沿切口看各层的包覆顺序。层厚不按比例。")
    return {
        "laminate":("沿切口从上向下读，各层厚度不按比例。","Read the cut from top to bottom. Thicknesses are illustrative."),
        "camera":("镜头与机身的相对位置。外观为概念设计。","Lens and camera body in a conceptual housing."),
        "instrument":("外壳与操作面的相对位置，屏幕未填入读数。","Conceptual front panel. No readings are simulated."),
        "conveyor":("相机与输送面的相对位置，支架外形仅供示意。","Camera placement above the belt. Mount geometry is illustrative."),
        "assembly":("按项目给出的部件与相对位置绘制，不用于加工。","Concept geometry based on the supplied components. Not a machining drawing."),
        "bending":("中间加载，两侧支承。示意图未模拟试样变形。","Central loading and two supports. Deformation is not simulated."),
        "impact":("落锤、试样和支承台在冲击前的相对位置。","Relative positions of the mass, specimen and base before impact."),
        "compression":("上下压板夹持试样，示意图未模拟试样变形。","Specimen between two platens. Deformation is not simulated."),
        "thermal":("对照容器与探头的布置，图中未给出温度读数。","Comparison vessels and probes. No temperature readings are shown."),
        "sequence":("箭头表示先后顺序，间距不代表时长。","Arrows indicate order, not elapsed time."),
        "comparison":("按原值共用零点，横条长度表示数值的绝对大小。","Bars use a common zero and show the magnitude of each value."),
        "paired":("逐行比较圆点和菱形。两个标记的水平距离表示差值。","Read each row from the circle to the diamond. Horizontal separation shows the difference."),
    }[m][en]


def description(s):
    """Make the figure useful without its colors or its pixels."""
    fields=[s["title"]]
    if s["model"]=="comparison":
        fields += [s["unit"],*(" ".join(pair) for pair in zip(s["labels"],s["values"]))]
    if s["model"]=="paired":
        fields += [s["unit"],*s["groups"],*(" / ".join(row) for row in zip(s["labels"],s["values"],s["second"]))]
    if s["model"]=="sequence":
        fields += s["steps"]
    if s["model"] in ("laminate","tube"):
        fields += [" ".join([p["name"],p.get("detail","")]).strip() for p in s["layers"]]
    if s["kind"] in ("equipment","experiment") or s["model"]=="assembly":
        from figure_models import SCENES
        fields += [name for name,_ in SCENES[s["model"]](s,"#214D8E").labels.values()]
    return " · ".join(fields)


def apply_decoration_limits(spec,rules):
    """Cover reliefs and little table bars are also generated illustrations."""
    suppress=("max_figures" in rules or rules.get("allow_images") is False
              or rules.get("allow_generated") is False)
    if (suppress or rules.get("allow_depth") is False) and spec.get("cover"):
        spec["cover"]["art"]="none"
    if suppress:
        for b in spec.get("blocks",[]):
            if b.get("type")=="table":
                b["bars"]=False
    if rules.get("allow_depth") is False:
        for b in spec.get("blocks",[]):
            if b.get("type") in FIGS:
                for item in [b,*b.get("items",[])]:
                    item["depth"]=False
    if rules.get("monochrome"):
        spec["document_style"]=spec["theme"]="mono"


def check_diagrams(spec,rules):
    # A hand-authored recipe is still a generated image. Stop before rendering
    # instead of silently removing a requested figure or changing its geometry.
    for block in spec.get("blocks",[]):
        if block.get("type")!="diagram":
            continue
        kind=block.get("spec",{}).get("kind")
        if (rules.get("allow_generated") is False or rules.get("allow_images") is False
                or rules.get("max_figures")==0 or rules.get("allow_depth") is False
                and kind in (*KINDS[:3],"depth_layers","isometric_layers")):
            raise ValueError("An explicit diagram conflicts with the competition rules. Review this figure before rendering.")


def allowed(spec,layout,rules):
    return not (
        spec.get("illustrate") is False or spec.get("auto_visuals") is False or
        layout.get("auto_visuals") is False or rules.get("allow_images") is False or
        rules.get("allow_generated") is False or rules.get("locked_layout") or spec.get("template_fill")
    )


def plan(spec,layout=None,rules=None):
    """Return an independent spec and reasons. Existing images win every occupied section."""
    layout=layout or {}
    rules=rules or {}
    result=deepcopy(spec)
    check_diagrams(result,rules)
    apply_decoration_limits(result,rules)
    inserted=[]
    skipped=[]
    blocks=result.get("blocks",[])
    if not allowed(result,layout,rules):
        return result,inserted,skipped
    max_add=layout.get("max_figures",6)
    if type(max_add) is not int or max_add<0:
        raise ValueError("max_figures must be a nonnegative integer")
    manual=sum(2 if b.get("type")=="figure_pair" else 1 for b in blocks if b.get("type") in FIGS)
    space=min(max_add,max(0,rules.get("max_figures",manual+max_add)-manual),12)
    if not space:
        return result,inserted,skipped
    language=layout.get("language") or spec.get("language")
    en=not (str(language).lower().startswith("zh") if language else
            any(includes(str(b.get("text",""))+str(b.get("headers","")),r"[\u3400-\u9fff]") for b in blocks))
    margins=spec.get("margins_cm") or {}
    usable=21-sum(max(1.5,float(margins.get(k,2.35))) for k in ("left","right"))
    width=min(positive(layout.get("width_cm",15.45)),usable*.96)
    height=positive(layout.get("max_height_cm",10))
    ppi=max(positive(layout.get("min_ppi",150)),positive(rules.get("min_ppi",150)))
    pixels=min(2400,spec.get("max_image_px",2200) or 2400)
    exclude=[fold(s) for s in strings(layout.get("exclude")) if fold(s)]
    # Disabled ancestors apply at every nested heading. Page breaks delimit distinct plates.
    levels={}
    slots=[]
    section=""
    slot=[]
    occupied=False
    for i,b in enumerate(blocks):
        kind=b.get("type","paragraph")
        if kind in HEADINGS or kind=="page_break":
            if slot and not occupied:
                slots.append((section,slot))
            slot=[]
            occupied=False
            if kind in HEADINGS:
                level=HEADINGS[kind]
                levels={k:v for k,v in levels.items() if k<level}
                section=b.get("text","")
                levels[level]=(b.get("illustrate") is False or b.get("project_only") or b.get("fixed")
                               or bool(EVIDENCE.search(section) or PRIVATE.search(section))
                               or any(e in fold(section) for e in exclude)
                               or b.get("purpose") in ("results","impact","validation"))
            continue
        if kind in FIGS:
            occupied=True
        elif (not any(levels.values()) and b.get("illustrate") is not False and b.get("visual") is not False
              and not b.get("fixed") and not b.get("project_only") and b.get("purpose") not in ("results","impact","validation")):
            slot.append((i,b))
    if slot and not occupied:
        slots.append((section,slot))
    simulated=any(includes(str(b.get("text",""))+" "+str(b.get("caption","")),r"模拟值|模拟读数|虚构|教学演示|模拟记录|模拟数据|示例数字|示例数据|演示数据|fictitious|fictional|synthetic data|simulated data|illustrative data") for b in blocks)
    proposals=[]
    for heading,slot in slots:
        # Explicit instructions in this section outrank any automatic suggestion.
        explicit=any(isinstance(b.get("visual"),dict) for _,b in slot)
        for position,(index,b) in enumerate(slot):
            if explicit and not isinstance(b.get("visual"),dict):
                continue
            raw=heading+" "+str(b.get("text",""))+" "+str(b.get("caption",""))
            if b.get("type")=="table":
                raw+=" "+str(b.get("headers",[]))+" "+str(b.get("rows",[]))
            if PRIVATE.search(raw) or EVIDENCE.search(raw) or any(e in fold(raw) for e in exclude):
                continue
            try:
                data=candidates(b,heading,en)
                if not data and not explicit and position and b.get("type","paragraph")=="paragraph":
                    prev_index,prev=slot[position-1]
                    lead=prev.get("text","")
                    if (prev_index+1==index and prev.get("type","paragraph")=="paragraph"
                            and not (PRIVATE.search(lead) or EVIDENCE.search(lead) or NOCONFIRM.search(lead))
                            and not any(e in fold(lead) for e in exclude)):
                        combined=lead+" "+b.get("text","")
                        if len(combined)<640 and not NOCONFIRM.search(combined):
                            data=scene(heading.rstrip("？?")+"。"+combined,en)
                if not data:
                    if includes(raw,HINT) or b.get("visual") is True:
                        skipped.append({"block":index,"reason":"insufficient_or_ambiguous_description"})
                    continue
                if data.get("kind") in KINDS[:3] and rules.get("allow_depth") is False:
                    skipped.append({"block":index,"reason":"flat_only"})
                    continue
                if simulated and data.get("model") in ("comparison","paired"):
                    data={**data,"illustrative":True}
                s=validate({"language":"en" if en else "zh",**data})
                if b.get("visual_caption") is not None:
                    value=words(b["visual_caption"],150)
                    if EVIDENCE.search(value) or PRIVATE.search(value):
                        raise FigureError("Check the figure caption for proof claims or personal details")
                if any(e in fold(description(s)) for e in exclude):
                    continue
                w,h=dimensions(s)
                actual=min(width,height*w/h,pixels*2.54/ppi)
                if actual<11.8 or pixels<1400:
                    skipped.append({"block":index,"reason":"insufficient_print_area"})
                    continue
                rank=0 if isinstance(b.get("visual"),dict) else 1 if s["kind"]!="infographic" else 2
                proposals.append((rank,index,heading,s,actual,h/w))
                break
            except FigureError as exc:
                skipped.append({"block":index,"reason":str(exc)})
    ids=set()
    selection=[]
    for rank,i,heading,s,width_cm,ratio in sorted(proposals,key=lambda v:v[:2]):
        key=sha256(json.dumps(s,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        if key in ids or len(ids)>=space:
            skipped.append({"block":i,"reason":"duplicate" if key in ids else "figure_limit"})
            continue
        ids.add(key)
        selection.append((i,heading,s,width_cm,ratio,key))
    for n,(i,heading,s,width_cm,ratio,key) in enumerate(sorted(selection),1):
        source=blocks[i+n-1]
        # Do not renumber or invalidate existing manual figure references.
        prefix=(("Illustration " if en else "示意图 ")+str(n)) if manual else (("Figure " if en else "图 ")+str(n))
        title=prefix+"　"+(source.get("visual_caption") or caption(s))
        uid="original-"+key[:16]
        while any(b.get("id")==uid for b in blocks):
            uid+="-auto"
        w=math.floor(width_cm*100)/100
        block={"id":uid,"type":"diagram","spec":s,"caption":title,"alt":description(s),
               "width_cm":w,"max_height_cm":height,"depth":False,
               "auto_figure":True,"optional":not isinstance(source.get("visual"),dict),
               "caption_position":layout.get("caption_position","below")}
        inserted.append({"id":uid,"after_block":i,"section":heading,"kind":s["kind"],"model":s["model"],
                         "width_cm":w,"height_cm":round(w*ratio,2),"effective_ppi":int(pixels*2.54/w),
                         "source":"project","usage":"schematic","input":"provided" if isinstance(source.get("visual"),dict) else "inferred",
                         "recipe_sha256":key})
        source.pop("visual",None)
        if s["model"] in ("comparison","paired") and source.get("type")=="table":
            source["bars"]=False
        blocks.insert(i+n,block)
    return result,inserted,skipped
