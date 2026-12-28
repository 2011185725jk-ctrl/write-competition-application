"""Typeset original illustrations from a portable, data-only recipe.

Local fonts are rasterized, never packaged. Every plate carries a readable
status even if the PNG is separated from the manuscript. Source text belongs
to the contributor. Generated geometry must never be treated as evidence.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageColor
from document_style import LEGACY, STYLES, palette
from figure_models import SCENES
from model_view import FINISH, render

WIDTH=2400
MODELS={"cutaway":("laminate","tube","assembly"),"equipment":("instrument","camera","conveyor","assembly"),
        "experiment":("compression","impact","bending","thermal","assembly"),"infographic":("comparison","paired","sequence")}
KINDS=tuple(MODELS)
COMMON={"kind","model","language","title","theme","accent","font_family"}
FIELDS={"laminate":{"layers"},"tube":{"layers"},"instrument":{"probe","buttons"},
        "camera":{"mount"},"conveyor":{"lights","parcel","barcode"},"assembly":{"parts","view"},
        "compression":{"load_cell","round_sample","sample"},"bending":{"load_cell","sample"},
        "impact":{"round_sample","sample"},"thermal":{"groups","water","jacket"},
        "comparison":{"values","labels","unit","basis","illustrative"},
        "paired":{"values","second","labels","groups","unit","basis","illustrative"},"sequence":{"steps"}}
LABELS={"cutaway":("结构剖面","Section view"),"equipment":("设备构想","Device concept"),
        "experiment":("实验布置","Test setup"),"infographic":("信息图","Infographic")}
NAMES={"tube":("管壁层序","Pipe wall"),"laminate":("材料层序","Layer order"),
       "camera":("相机外观","Camera"),"instrument":("检测仪外观","Instrument"),
       "conveyor":("传送带检测工位","Inspection station"),"assembly":("部件布置","Component layout"),
       "compression":("平板压缩","Compression"),"bending":("三点弯曲","Three-point bending"),
       "impact":("落锤冲击","Drop test"),"thermal":("测温对照","Temperature comparison"),
       "sequence":("工作流程","Workflow"),"comparison":("分组比较","Comparison"),
       "paired":("两组对照","Paired comparison")}


class FigureError(ValueError):
    """A missing fact or illegible label should never produce a deceptive image."""


def words(value, limit=32):
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit:
        raise FigureError(f"Use a nonempty label up to {limit} characters")
    if re.search(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]|https?://|www\.|[@＠]|\d{11,}|身份证|手机号|学号|<[^>]+>",value,re.I):
        raise FigureError("Remove hidden controls, links or contact details from figure labels")
    return value.strip()


def color(s):
    if not isinstance(s,str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",s):
        raise FigureError("Use a hexadecimal #RRGGBB color")
    return s


def items(value, minimum, maximum):
    if not isinstance(value,list) or not minimum<=len(value)<=maximum:
        raise FigureError(f"Expected {minimum}–{maximum} items")
    return value


def number(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not -1000<=x<=1000:
        raise FigureError("Invalid relative coordinate")
    return x


def label(item,part=False):
    if isinstance(item,str):
        item={"name":item}
    if not isinstance(item,dict):
        raise FigureError("Check the layer or component label")
    if not part and set(item)-{"name","detail","color"}:
        raise FigureError("Unexpected material layer fields")
    item["name"]=words(item.get("name"),32)
    if "detail" in item:
        item["detail"]=words(item["detail"],38)
    if "color" in item:
        color(item["color"])
    return item


def measurement(v):
    if type(v) not in (int,float,str):
        raise FigureError("Supply a numeric value")
    token=str(v).strip().replace("−","-").replace("％","%")
    if not re.fullmatch(r"[+-]?(?:\d{1,10}|\d{1,3}(?:,\d{3}){1,3})(?:\.\d{1,6})?%?",token):
        raise FigureError("Keep ranges, mixed units and missing values in the original table")
    return float(token.rstrip("%").replace(",",""))


def validate(spec):
    if not isinstance(spec,dict):
        raise FigureError("Expected a figure object")
    s=deepcopy(spec)
    kind,model=s.get("kind"),s.get("model")
    if not isinstance(kind,str) or kind not in MODELS or model not in MODELS[kind]:
        raise FigureError("Choose a supported figure kind and model")
    if set(s)-COMMON-FIELDS[model]:
        raise FigureError("Unexpected properties for this figure model")
    if "font_family" in s and (not isinstance(s["font_family"],str) or not re.fullmatch(r"[\w .-]{1,70}",s["font_family"])):
        raise FigureError("Use only an installed font family name")
    if "theme" in s and (not isinstance(s["theme"],str) or s["theme"] not in {*STYLES,*LEGACY}):
        raise FigureError("Choose a supported manuscript palette")
    if "language" in s and (not isinstance(s["language"],str) or not s["language"].lower().startswith(("en","zh"))):
        raise FigureError("Choose zh or en for figure labels")
    en=str(s.get("language","zh")).lower().startswith("en")
    s["language"]="en" if en else "zh"
    s["title"]=words(s.get("title",NAMES[model][en]),55)
    if "accent" in s:
        color(s["accent"])
    for flag in ("lights","parcel","barcode","buttons","probe","mount","round_sample","load_cell","jacket","water","illustrative"):
        if flag in s and type(s[flag]) is not bool:
            raise FigureError("Module flags must be Boolean")
    if "sample" in s:
        s["sample"]=words(s["sample"],26)
    if "groups" in s:
        s["groups"]=[words(v,24) for v in items(s["groups"],2,2)]
    if model in ("laminate","tube"):
        s["layers"]=[label(v) for v in items(s.get("layers"),2,6)]
    elif model=="assembly":
        count=0
        has_cut=False
        if "view" in s:
            az,el=map(number,items(s["view"],2,2))
            if not (-180<=az<=180 and 7<=el<=80):
                raise FigureError("Use azimuth -180..180 and elevation 7..80 degrees")
        for part in items(s.get("parts"),2,60):
            if not isinstance(part,dict) or part.get("shape") not in ("box","post"):
                raise FigureError("Custom components use box or post")
            extra={"radius","angle","notch"} if part["shape"]=="box" else {"axis","bore","cut"}
            if set(part)-{"shape","name","detail","at","size","color","finish"}-extra or ("detail" in part and "name" not in part):
                raise FigureError("Unexpected component fields")
            if "name" in part:
                count+=1
                label(part,part=True)
            if "color" in part:
                color(part["color"])
            if not isinstance(part.get("finish","matte"),str) or part.get("finish","matte") not in FINISH:
                raise FigureError("Unknown surface finish")
            for v in items(part.get("at"),3,3):
                number(v)
            dims=3 if part["shape"]=="box" else 2
            if min(number(v) for v in items(part.get("size"),dims,dims))<.05:
                raise FigureError("Choose positive relative sizes")
            if part["shape"]=="box":
                number(part.get("angle",0))
                if not 0<=number(part.get("radius",0))<min(part["size"][:2])/2:
                    raise FigureError("Invalid corner radius")
                if "notch" in part:
                    if part.get("radius") or any(abs(number(v))>=d/2 for v,d in zip(items(part["notch"],2,2),part["size"])):
                        raise FigureError("Place a cut strictly inside a square-cornered box")
                    has_cut=True
            else:
                if (type(part.get("axis",2)) is not int or part.get("axis",2) not in (0,1,2)
                        or type(part.get("cut",False)) is not bool
                        or not 0<=number(part.get("bore",0))<part["size"][0]):
                    raise FigureError("Invalid cylinder or bore")
                has_cut|=part.get("cut",False)
        if kind=="cutaway" and not has_cut:
            raise FigureError("A custom section needs a cut cylinder or a notched box")
        if not 1<=count<=6:
            raise FigureError("Label between 1 and 6 visible parts")
    elif model in ("comparison","paired"):
        s["labels"]=[words(v,30) for v in items(s.get("labels"),2,7)]
        keys=["values"]
        if model=="paired":
            if len(set(s.get("groups",[])))!=2:
                raise FigureError("Supply two distinct labels for the paired columns")
            keys.append("second")
        all_values=[]
        for key in keys:
            s[key]=[str(x).strip() for x in items(s.get(key),len(s["labels"]),len(s["labels"]))]
            all_values.extend(s[key])
        numbers=[measurement(v) for v in all_values]
        if len(set(s["labels"]))<len(s["labels"]) or max(map(abs,numbers))==0:
            raise FigureError("Check duplicate categories or an all-zero series")
        percentages=[x.endswith(("%","％")) for x in all_values]
        if any(percentages)!=all(percentages):
            raise FigureError("Mixed percentages and numbers")
        s["unit"]=words(s.get("unit","%" if all(percentages) else ""),18)
        if all(percentages) and s["unit"] not in ("%","％"):
            raise FigureError("Conflicting units")
        if "basis" in s:
            s["basis"]=words(s["basis"],52)
    elif model=="sequence":
        s["steps"]=[words(v,30) for v in items(s.get("steps"),3,5)]
    return s


@lru_cache(maxsize=16)
def font_files(chinese, bold, preferred):
    # Prefer installed families. A user-supplied value is only a family name.
    candidates=[]
    if preferred and re.fullmatch(r"[\w .-]{1,70}",preferred):
        candidates.append(preferred)
    candidates+=["Microsoft YaHei","Noto Sans CJK SC","Source Han Sans SC","Noto Sans SC",
                 "PingFang SC","WenQuanYi Micro Hei","SimHei","SimSun"] if chinese else [
                 "Arial","Liberation Sans","DejaVu Sans"]
    defaults=["msyhbd.ttc" if bold else "msyh.ttc","simhei.ttf","simsun.ttc"] if chinese else [
              "arialbd.ttf" if bold else "arial.ttf","DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"]
    paths=[]
    if not preferred or preferred in ("Microsoft YaHei","Arial"):
        # Pillow can resolve installed Windows fonts directly. Avoid a font
        # catalogue scan for an ordinary Chinese manuscript.
        try:
            ImageFont.truetype(defaults[0],24)
            return tuple(defaults)
        except OSError:
            pass
    try:
        from matplotlib import font_manager as fm
        available={f.name for f in fm.fontManager.ttflist}
        for name in candidates:
            if name in available:
                faces=[f for f in fm.fontManager.ttflist if f.name==name]
                def rank(f):
                    weight=f.weight if isinstance(f.weight,int) else fm.weight_dict.get(f.weight,400)
                    return f.style!="normal",abs(weight-(700 if bold else 400)),f.fname
                paths.extend(f.fname for f in sorted(faces,key=rank))
    except (ImportError,ValueError):
        pass
    return tuple(dict.fromkeys(paths+defaults))


@lru_cache(maxsize=128)
def face(path,size):
    return ImageFont.truetype(path,size)


@lru_cache(maxsize=1024)
def supported(path,chars):
    try:
        ff=face(path,34)
        missing=bytes(ff.getmask("\U0010ffff"))
        return all(c.isspace() or (ff.getbbox(c) and bytes(ff.getmask(c))!=missing) for c in chars)
    except (OSError,ValueError):
        return False


def font(text,size,bold=False,preferred=None):
    chinese=any(ord(c)>0x2fff for c in text)
    chars="".join(sorted(set(text)))
    for path in font_files(chinese,bold,preferred if chinese else None):
        if supported(path,chars):
            return face(path,size)
    raise FigureError("Install an appropriate local font (e.g. Noto Sans CJK SC) or use supported labels")


def fit(value,width,size,minimum=42,bold=False,preferred=None):
    f=font(value,size,bold,preferred)
    while f.getlength(value)>width and size>minimum:
        size-=1
        f=font(value,size,bold,preferred)
    if f.getlength(value)>width:
        raise FigureError("Shorten the figure label or divide the diagram")
    return f


def split_lines(value,width,size,maximum=2,minimum=42,bold=False,preferred=None):
    for pts in range(size,minimum-1,-2):
        f=font(value,pts,bold,preferred)
        lines=[]
        current=""
        for token in re.findall(r"[A-Za-z0-9_./%+\-]+|.[，。、：；）！？]?",value):
            if f.getlength(current+token)>width:
                lines.append(current.strip())
                current=""
            current+=token if current else token.lstrip()
        if current:
            lines.append(current.strip())
        if lines and len(lines)<=maximum and all(l and f.getlength(l)<=width for l in lines):
            return lines,f
    raise FigureError("Shorten the figure label; text was not clipped")


def blend(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(ImageColor.getrgb(a),ImageColor.getrgb(b)))


def spread_leaders(hints):
    """Assign a different visible row to each leader, with no crossings.

    For every label, the nearest eligible surface pixel has already been found
    on each scan line. A prefix minimum keeps the joint search linear in the
    height, even for a model with six tightly stacked parts.
    """
    if not hints:
        return []
    hints.sort(key=lambda h:(h[0],h[1],h[4]))
    count=len(hints)
    ys=np.arange(len(hints[0][5]),dtype=int)
    offsets=[534+round((i-(count-1)/2)*min(292,985/count)) for i in range(count)]
    for spacing in (88,62,44):
        prev=[]
        for i,(_,_,_,_,_,local,_) in enumerate(hints):
            score=local+.26*(ys-offsets[i])**2
            if i:
                best=np.minimum.accumulate(total)
                choices=np.maximum.accumulate(np.where(total==best,ys,-1))
                prev.append(choices[np.maximum(0,ys-spacing)])
                score[:spacing]=np.inf
                score[spacing:]+=best[:-spacing]
            total=score
        if not np.isfinite(total).any():
            continue
        rows=[int(total.argmin())]
        for choices in reversed(prev):
            rows.append(int(choices[rows[-1]]))
        return [(row+145,int(h[6][row]),*h[2:5]) for h,row in zip(hints,reversed(rows))]
    raise FigureError("Callouts would overlap. Use fewer labels or another assembly view.")


class Sheet:
    def __init__(self,s,height,theme,preferred):
        self.spec=s
        self.en=s["language"]=="en"
        self.image=Image.new("RGB",(WIDTH,height),"white")
        self.draw=ImageDraw.Draw(self.image)
        self.preferred=preferred
        swatch=palette(theme if theme in STYLES else "technical")
        if theme in LEGACY:
            swatch={**swatch,"accent":{"academic_blue":"1E3A5F","innovation_red":"84262B","eco_teal":"1E5E52"}[theme]}
        self.ink="#"+swatch["ink"]
        self.accent=s.get("accent","#"+swatch["accent"])
        self.muted="#"+swatch["muted"]
        self.line=blend(self.accent,"#ffffff",.77)
        self.pale=blend(self.accent,"#ffffff",.947)
        self.theme=theme

    def text(self,x,y,value,size,span,bold=False,fill=None,anchor="lm",minimum=42):
        f=fit(value,span,size,minimum,bold,self.preferred)
        self.draw.text((x,y),value,fill=fill or self.ink,font=f,anchor=anchor)

    def lines(self,x,y,value,size,span,bold=True,fill=None,anchor="lm",maximum=2,minimum=42):
        lines,f=split_lines(value,span,size,maximum,minimum,bold,self.preferred)
        for i,txt in enumerate(lines):
            self.draw.text((x,y+(i-(len(lines)-1)/2)*f.size*1.19),txt,
                           fill=fill or self.ink,font=f,anchor=anchor)
        return len(lines)*1.19*f.size

    def header(self,note):
        self.draw.rectangle((30,29,46,101),self.accent)
        self.text(79,64,self.spec["title"],61,1445,True)
        self.text(2366,64,note,45,810,False,self.muted,"rm",39)
        self.draw.line((30,135,2370,135),fill=self.line,width=3)

    def model(self):
        spec=self.spec
        kind=spec["kind"]
        note={"cutaway":("剖面示意 · 非等比例","Section · not to scale"),
              "equipment":("外观概念图 · 非实拍","Concept render · not a photo"),
              "experiment":("实验方案示意 · 非现场照片","Proposed setup · not a photo")}[kind][self.en]
        self.header(note)
        accent=self.accent
        if self.theme in ("scholar","business","editorial"):
            accent={"scholar":"#993D36","business":"#216551","editorial":"#A4532C"}[self.theme]
        model=SCENES[spec["model"]](spec,spec.get("accent",accent))
        obj,ids=render(model,1510,1070)
        self.image.paste(obj,(0,145))
        # Pick visible pixels on each solid, never a hidden model-space center.
        # Prioritize the right, front-facing surface for legible noncrossing leaders.
        hints=[]
        for key,(name,detail) in model.labels.items():
            parts=[i for i,v in enumerate(model.parts,1) if v[-1]==key]
            yy,xx=np.nonzero(np.isin(ids,parts))
            if len(xx)<100:
                raise FigureError("A labeled component is hidden. Change its placement or omit its callout.")
            tx=np.quantile(xx,.79)
            close=np.abs(xx-tx)<max(9,(xx.max()-xx.min())*.09)
            ty=np.median(yy[close]) if np.any(close) else np.median(yy)
            if spec["model"]=="tube":
                # Follow the exposed outer-to-inner sequence rather than labeling
                # all shells at their common centerline.
                u=(int(key)-1)/(len(model.labels)-1)
                tx=np.quantile(xx,.68+.14*u)
                ty=208+671*u
            # Move away from a silhouette or seam when enough surface is available.
            tag_map=np.isin(ids,parts)
            for radius in (16,8,4):
                interior=np.ones(len(xx),bool)
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    interior &= tag_map[yy+dy*radius,xx+dx*radius]
                if interior.any():
                    xx,yy=xx[interior],yy[interior]
                    break
            distance=((xx-tx)**2+(yy-ty)**2)
            pos=np.argmin(distance)
            local=np.full(ids.shape[0],np.inf)
            np.minimum.at(local,yy,distance)
            nearest=np.zeros(ids.shape[0],int)
            take=distance==local[yy]
            nearest[yy[take]]=xx[take]
            hints.append((int(yy[pos]),int(xx[pos]),name,detail,key,local,nearest))
        hints=spread_leaders(hints)
        count=len(hints)
        gap=min(292,985/count)
        for i,(y,x,name,detail,key) in enumerate(hints):
            end=679+round((i-(count-1)/2)*gap)
            bend=1395
            points=[(x,y),(max(x+14,bend),y),(1527,end),(1586,end)]
            for c,width in (("white",10),(self.accent,4)):
                self.draw.line(points,fill=c,width=width,joint="curve")
            self.draw.ellipse((x-20,y-20,x+20,y+20),fill="white",outline=self.accent,width=3)
            self.draw.ellipse((x-10,y-10,x+10,y+10),fill=self.accent)
            self.draw.line((1587,end,1612,end),fill=self.accent,width=10)
            if detail:
                self.text(1640,end-31,name,54,730,True)
                self.text(1640,end+36,detail,45,730,False,self.muted,minimum=39)
            else:
                self.lines(1640,end,name,55,730)

    def comparison(self):
        s=self.spec
        labels,values=s["labels"],s["values"]
        numbers=[measurement(v) for v in values]
        unit=s["unit"]
        tag=("Illustrative data" if self.en else "示例数据") if s.get("illustrative") else ("Comparison" if self.en else "数值对照")
        self.header(tag+"  ·  "+unit)
        lo,hi=min(0,min(numbers)),max(0,max(numbers))
        pos=lambda v: round(642+(v-lo)/(hi-lo)*1240)
        zero=pos(0)
        bottom=195+137*len(values)
        self.draw.line((zero,182,zero,bottom),fill=self.ink,width=4)
        self.text(zero,bottom+37,"0",43,100,True,self.muted,"mm")
        for i,(title,val,num) in enumerate(zip(labels,values,numbers)):
            y=256+137*i
            self.lines(30,y,title,50,560,bold=False,minimum=41)
            self.draw.line((642,y,1882,y),fill=self.line,width=3)
            col=self.accent if num>=0 else "#9D4328"
            end=pos(num)
            if num:
                self.draw.rectangle((min(zero,end),y-29,max(zero,end),y+29),fill=col)
                if num<0:
                    for x in range(end+5,zero-38,25):
                        self.draw.line((x,y+27,x+30,y-27),fill=blend(col,"#ffffff",.45),width=4)
            else:
                self.draw.ellipse((zero-14,y-14,zero+14,y+14),fill="white",outline=self.ink,width=5)
            self.text(2366,y,val,55,440,True,col,"rm",minimum=40)
        if "basis" in s:
            self.draw.line((30,bottom+90,2370,bottom+90),fill=self.line,width=3)
            self.text(32,bottom+148,s["basis"],44,2320,False,self.muted,minimum=39)

    def paired(self):
        """A shared zero, a hollow circle and a filled diamond remain distinct in print."""
        s=self.spec
        colors=[self.muted,self.accent]
        first,second=[list(map(measurement,s[k])) for k in ("values","second")]
        low=min(0,*first,*second)
        high=max(0,*first,*second)
        tag=("Illustrative data" if self.en else "示例数据") if s.get("illustrative") else ("Paired values" if self.en else "两组对照")
        self.header(tag+"  ·  "+s["unit"])
        def mark(x,y,variant,r=19):
            if variant:
                self.draw.polygon([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],colors[1])
            else:
                self.draw.ellipse((x-r,y-r,x+r,y+r),outline=colors[0],fill="white",width=6)
        for i,key in enumerate(s["groups"]):
            right=1954+i*412
            f=fit(key,330,46,39,True,self.preferred)
            self.draw.text((right,204),key,font=f,fill=colors[i],anchor="rm")
            mark(round(right-f.getlength(key)-35),204,i,16)
        self.draw.line((30,265,2370,265),fill=self.line,width=3)
        xpos=lambda v:round(593+(v-low)/(high-low)*921)
        axis=xpos(0)
        self.text(axis,204,"0",41,66,True,self.muted,"mm",39)
        if 0<len(s.get("basis",""))<=10:
            self.text(30,204,s["basis"],46,510,True,self.muted,"lm",39)
        end=268+len(first)*139
        self.draw.line((axis,257,axis,end),fill=self.muted,width=3)
        for i,(label,a,b) in enumerate(zip(s["labels"],first,second)):
            y=335+i*139
            self.lines(30,y,label,49,515,bold=False,minimum=41)
            self.draw.line((593,y,1514,y),fill=self.line,width=3)
            x1,x2=xpos(a),xpos(b)
            # Stack almost coincident marks vertically without changing either value.
            dy=22 if abs(x1-x2)<48 else 0
            self.draw.line((x1,y-dy,x2,y+dy),fill=blend(self.accent,"#ffffff",.35),width=9)
            mark(x1,y-dy,0)
            mark(x2,y+dy,1,22)
            self.text(1954,y,s["values"][i],53,358,False,colors[0],"rm",39)
            self.text(2366,y,s["second"][i],53,358,True,colors[1],"rm",39)
        if len(s.get("basis",""))>10:
            self.draw.line((30,end+10,2370,end+10),fill=self.line,width=3)
            self.text(32,end+66,s["basis"],44,2320,False,self.muted,minimum=39)

    def sequence(self):
        from step_symbols import paint,symbol
        s=self.spec
        self.header("Sequence · schematic" if self.en else "流程示意")
        steps=s["steps"]
        step=2300/len(steps)
        symbols=[symbol(name) for name in steps]
        pictorial=all(symbols) and len(set(symbols))>1
        for i,name in enumerate(steps):
            x=round(50+step*(i+.5))
            if i<len(steps)-1:
                end=round(x+step-113)
                self.draw.line((x+113,329,end,329),fill=self.accent,width=5)
                self.draw.polygon([(end-22,314),(end+3,329),(end-22,344)],self.accent)
            self.draw.ellipse((x-94,235,x+94,423),fill=self.pale)
            if pictorial:
                paint(self.draw,symbols[i],x,329,self.ink,self.accent)
                self.draw.ellipse((x-117,208,x-47,278),fill=self.accent)
                self.text(x-82,243,str(i+1),44,63,True,"white","mm")
            else:
                self.draw.arc((x-94,235,x+94,423),-90,-90+360*(i+1)/len(steps),self.accent,width=8)
                self.text(x,329,f"{i+1:02}",74,146,True,self.accent,"mm")
            self.lines(x,546,name,53,step-42,maximum=3,minimum=41)


def dimensions(s):
    if s["model"]=="paired":
        return WIDTH,292+139*len(s["values"])+(100 if len(s.get("basis",""))>10 else 0)
    if s["model"]=="comparison":
        return WIDTH,280+137*len(s["values"])+(115 if "basis" in s else 0)
    if s["model"]=="sequence":
        return WIDTH,677
    return WIDTH,1220


def draw(spec,theme="technical",preferred=None):
    spec=validate(spec)
    sheet=Sheet(spec,dimensions(spec)[1],theme,preferred or spec.get("font_family"))
    if spec["model"]=="comparison":
        sheet.comparison()
    elif spec["model"]=="paired":
        sheet.paired()
    elif spec["model"]=="sequence":
        sheet.sequence()
    else:
        sheet.model()
    return sheet.image.convert("L") if theme=="mono" else sheet.image


def generate(spec,out_path,theme="technical",font_name=None):
    img=draw(spec,theme,font_name)
    target=Path(out_path)
    target.parent.mkdir(parents=True,exist_ok=True)
    img.save(target,format="PNG",dpi=(360,360))
    return target
