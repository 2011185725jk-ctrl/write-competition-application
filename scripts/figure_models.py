"""Original procedural models. Omit unmentioned functional modules and all readings."""
from __future__ import annotations

from math import cos, radians, sin
import re
from model_view import Model


INK = "#112535"
DARK = "#243B50"
EDGE = "#586F83"
SILVER = "#B2C4D2"
PALE = "#DCE4EB"
GOLD = "#ECA34E"
COPPER = "#AF6E40"
EMERALD = "#1D9088"
AZURE = "#719FBE"
GLASS = "#051529"


def finish_for(layer, i):
    name=layer["name"]
    if re.search("纤维|编织|织物|fiber|fabric|weave",name,re.I):
        skin="weave"
    elif re.search("棉|泡沫|海绵|foam|sponge",name,re.I):
        skin="foam"
    elif re.search("金属|钢|铜|铝|steel|alloy|metal|alum|copper",name,re.I):
        skin="metal"
    else:
        skin="matte"
    return layer.get("color", [DARK,GOLD,"#459B9F",SILVER,"#825B54",AZURE][i]),skin


def section(spec, accent):
    tube=spec["model"]=="tube"
    layers=spec["layers"]
    m=Model((.83,-1,.59) if tube else (.62,-1,.66))
    n=len(layers)
    for i,layer in enumerate(layers):
        color,finish=finish_for(layer,i)
        key=str(i+1)
        m.tag(key,layer["name"],layer.get("detail",""))
        if tube:
            step=30/n
            r=57-i*step
            # Individual shells share the same bore axis. A quadrant is removed
            # through every shell, with stepped ends revealing their order.
            m.post(-112,0,57,r,142+82*i/(n-1),color,finish,key,axis=0,
                   bore=r-step,cut=True,bevel=.57)
        else:
            h=66/n
            u=i/(n-1)
            m.box(0,0,(n-i-1)*h,188,134,h,color,finish,key,bevel=.68,
                  notch=(-32+110*u,28-81*u) if i<n-1 else None)
    return m


def head(m,x,y,z,accent,tag):
    """A downward looking sensor on a gantry, mounted by its back face."""
    m.box(x,y,z+14,34,31,27,accent,"enamel",tag,radius=2.4)
    m.box(x,y,z+14,34.6,31.6,3,INK,"alloy",tag,radius=2.1)
    for j in range(-10,11,4):
        m.box(x+j,y-15.65,z+24,1.8,.65,12,DARK,"dark",tag)
    m.post(x,y,z+10,13,4,EDGE,tag=tag)
    for j in range(4):
        m.post(x,y,z+2.5*j,11.2 if j%2 else 12,2.5,INK if j%2 else DARK,tag=tag)


def camera(spec,accent):
    # A standalone industrial camera. No brand, resolution, ratings or serial numbers.
    m=Model((.59,-1,.46))
    en=spec["language"]=="en"
    m.tag("body","Camera body" if en else "相机机身")
    m.tag("lens","Lens" if en else "镜头")
    m.box(0,13,0,108,82,94,accent,"enamel","body",radius=5,bevel=2)
    m.box(0,50,1,109,17,92,INK,"alloy","body",radius=3)
    m.box(0,-29,0,110,9,94,EDGE,"alloy","body",radius=2)
    m.box(0,-33,1,108,4,92,DARK,"metal","body",radius=1.6)
    for x in (-46,46):
        for z in (8,86):
            m.post(x,-36,z,3.4,1,SILVER,axis=1)
            m.post(x,-36.3,z,1.5,.35,INK,axis=1)
    for y in range(-15,39,5):
        m.box(54,y,14,.6,2,66,DARK,"dark","body")
        m.box(0,y,93.7,72,2,.7,DARK,"alloy","body")
    if spec.get("mount"):
        m.tag("mount","Mount" if en else "固定座")
        m.box(0,14,-7,138,58,7,SILVER,"metal","mount",radius=4)
        for x in (-62,62):
            for y in (-4,32):
                m.post(x,y,0,4,.7,INK)
    for start,h,r,c in [(-42,7,38,SILVER),(-46,4,36,INK),(-50,4,32,GOLD),
                         (-75,25,31,INK),(-80,5,31,EDGE),(-90,10,32,DARK)]:
        m.post(0,start,47,r,h,c,"metal","lens",axis=1)
    for i in range(8):
        m.post(0,-54-i*2.6,47,32.4,1.42,DARK,"alloy","lens",axis=1)
    for i,col in enumerate([INK,EDGE,INK,DARK,EMERALD]):
        m.post(0,-94+i*.65,47,32-i*1.6,4.1-i*.65,col,"metal","lens",axis=1,bore=30.4-i*1.6)
    for i in range(6):
        m.post(0,-91+i*.12,47,24-i*2.7,1.1-i*.12,GLASS if i%2 else "#124053",
               "glass" if i%2 else "enamel","lens",axis=1,bore=21.3-i*2.7)
    m.post(0,-90.4,47,7.8,.55,GLASS,"glass","lens",axis=1)
    for x,z,r in [(-9,57,5),(-15,49,1.6),(11,38,2.5)]:
        m.post(x,-91.14,z,r,.45,"#BDE7F0" if x<0 else "#537CA8","enamel",axis=1)
    return m


def instrument(spec,accent):
    m=Model((.55,-1,.39))
    en=spec["language"]=="en"
    m.tag("case","Housing" if en else "仪器外壳")
    m.tag("screen","Display" if en else "显示屏")
    m.box(0,0,0,100,46,124,DARK,"alloy","case",radius=11,bevel=4)
    m.box(0,-9,1,101,32,124,PALE,"matte","case",radius=8,bevel=3.1)
    m.box(0,-24.9,44,82,3,68,INK,"enamel","screen",radius=1.4)
    m.box(0,-26.54,49,73,.42,58,GLASS,"glass","screen")
    m.box(0,-25,38,78,.5,1,accent,"metal","case")
    m.box(0,-5,0,101.8,45,7,accent,"enamel","case",radius=9)
    if spec.get("buttons"):
        m.tag("controls","Controls" if en else "操作按键")
        for i,x in enumerate((-23,0,23)):
            m.post(x,-26.3,22,8.6,1.3,EDGE,"dark","controls",axis=1)
            m.post(x,-27.4,22,7.5,1.1,accent if i==1 else DARK,"matte","controls",axis=1)
    if spec.get("probe"):
        m.tag("probe","Probe" if en else "探头")
        for z,r,h,col in ((124,14,4,EDGE),(128,12,7,INK),(135,10,23,SILVER),(158,10,3,accent)):
            m.post(0,-3,z,r,h,col,"metal","probe")
        for z in range(162,180,3):
            m.post(0,-3,z-1,8,1.6,INK,"dark","probe")
            m.post(0,-3,z+.6,10,1.4,SILVER,"metal","probe")
    return m


def conveyor(spec,accent):
    m=Model((.64,-1,.54))
    en=spec["language"]=="en"
    m.tag("camera","Camera" if en else "检测相机")
    m.tag("track","Conveyor" if en else "输送带")
    for x in (-104,104):
        for y in (-35,35):
            m.post(x,y,0,7,3,INK)
            m.box(x,y,3,10,10,22,EDGE,"metal")
    m.box(0,0,22,260,92,11,DARK,"metal","track",radius=2)
    m.box(0,0,33,260,78,3,accent,"matte","track")
    for y in (-42,42):
        m.box(0,y,24,262,7,12,SILVER,"metal","track")
        m.box(0,y,36,262,7,1,EDGE,"alloy","track")
        for x in range(-117,118,26):
            m.post(x,y-4,30,1.6,1,INK,axis=1)
    m.box(0,42,36,22,14,98,EDGE,"metal")
    m.box(0,9,134,28,82,8,SILVER,"metal")
    m.box(0,9,142,18,78,1.8,accent,"matte")
    head(m,0,0,93,accent,"camera")
    if spec.get("lights"):
        m.tag("light","Side lighting" if en else "两侧补光")
        for x in (-41,41):
            m.box(x,42,36,10,8,42,EDGE,"metal")
            m.box(x,4,78,12,82,6,DARK,"alloy","light")
            m.box(x,4,77,11,75,2,GOLD,"light","light")
            m.box(x,4,83,8,74,1.4,EDGE,"metal","light")
    if spec.get("parcel"):
        m.tag("object","Parcel" if en else "待检包裹")
        for x in (-88,78):
            m.box(x,0,36,52,45,30,"#DAAA71","matte","object")
            m.box(x,0,66,9,45,.3,"#FFE0A2","matte","object")
            m.box(x,-22.6,59,9,.2,7,"#FFE0A2","matte","object")
            if spec.get("barcode"):
                m.box(x+13,0,66,19,26,.36,"#FCF8ED","matte","object")
                for j in (0,2,4,5,7,10,12,13,16,19):
                    m.box(x+13,-10+j,66.36,13,.48 if j%2 else .82,.3,INK)
    return m


def mechanics(spec,accent):
    """Unloaded fixture geometry, with no measured deformation or fabricated reading."""
    m=Model((.40,-1,.405))
    en=spec["language"]=="en"
    bend=spec["model"]=="bending"
    drop=spec["model"]=="impact"
    m.tag("top",("Drop mass" if en else "落锤") if drop else
          ("Loading nose" if en else "加载压头") if bend else ("Upper platen" if en else "上压板"))
    m.tag("sample",spec.get("sample") or ("Specimen" if en else "试样"))
    m.tag("floor",("Supports" if en else "两侧支点") if bend else
          ("Base" if en else "支承台") if drop else ("Lower platen" if en else "下压板"))
    for x in (-72,72):
        for y in (-31,31):
            m.post(x,y,0,8,4,INK,"dark")
    m.box(0,0,4,180,90,17,DARK,"enamel",radius=5,bevel=1.6)
    m.box(0,0,21,178,89,4,SILVER,"metal",radius=4)
    m.box(0,-45.1,14,158,.2,1.8,accent,"metal")
    for x in (-74,74):
        m.post(x,0,25,13,4,EDGE)
        m.post(x,0,29,10,5,INK)
        m.post(x,0,34,7.4,118,SILVER)
        m.post(x,0,141,11,6,DARK)
        m.post(x,0,160,9,3,EDGE)
        m.post(x,0,163,5,2,INK)
    m.box(0,0,146,176,47,14,accent,"enamel",radius=4,bevel=1.5)
    m.box(0,-23.5,148,110,.24,1.2,PALE,"matte")
    if drop:
        m.post(0,0,125,17,21,EDGE,"metal")
        m.box(0,0,106,168,25,12,DARK,"alloy",radius=2)
        m.post(0,0,94,22,28,GOLD,"metal","top")
        m.post(0,0,89,17,5,INK,"alloy","top")
    else:
        m.post(0,0,160,21,9,EDGE)
        m.post(0,0,123,22,23,INK)
        m.post(0,0,118,23,5,SILVER)
        m.post(0,0,90,12,28,SILVER)
        m.post(0,0,83,18,7,DARK)
        if spec.get("load_cell"):
            m.tag("load","Load cell" if en else "力传感器")
            m.post(0,0,75,25,9,accent,"metal","load")
            m.post(0,0,73,24,2,INK)
        else:
            m.post(0,0,73,13,10,SILVER)
    if bend:
        for x in (-48,48):
            m.box(x,0,25,23,48,14,EDGE,"metal","floor")
            m.post(x,-23,46,7.6,46,DARK,"metal","floor",axis=1)
        m.box(0,0,53.6,125,32,6,GOLD,"matte","sample")
        m.post(0,-21,66.6,7,42,EDGE,"metal","top",axis=1)
    else:
        m.post(0,0,25,48,6,EDGE,"metal","floor")
        m.post(0,0,31,45,4,SILVER,"metal","floor")
        if spec.get("round_sample"):
            m.post(0,0,35,28,26 if not drop else 14,GOLD,"matte","sample")
        else:
            m.box(0,0,35,55,48,26 if not drop else 14,GOLD,"matte","sample",radius=2)
        if not drop:
            m.post(0,0,61,43,7,SILVER,"metal","top")
            m.post(0,0,68,41,5,EDGE,"metal","top")
    return m


def thermal(spec,accent):
    m=Model((.36,-1,.52))
    en=spec["language"]=="en"
    m.tag("sensor","Temperature probes" if en else "测温探头")
    fallback=["Vessel A","Vessel B"] if en else ["容器甲","容器乙"]
    m.box(0,0,0,214,96,7,DARK,"alloy",radius=6)
    m.box(0,0,7,211,94,2,SILVER,"metal",radius=5)
    for i,x in enumerate((-53,53)):
        key=str(i)
        m.tag(key,spec.get("groups",fallback)[i])
        m.post(x,0,9,36,2,INK)
        m.post(x,0,11,33,61,PALE,"enamel",key,bore=30)
        m.post(x,0,72,34,2,EDGE,"alloy",key,bore=30)
        m.post(x,0,11,30,2,EDGE)
        if spec.get("water"):
            m.post(x,0,13,29.8,46,"#6CAFC7","enamel")
        if i==1 and spec.get("jacket"):
            m.post(x,0,12,39,53,accent,"weave",key,bore=33)
            for z in (12,63):
                m.post(x,0,z,39.5,2,GOLD,"enamel",key,bore=33)
        m.post(x,36,9,4,109,EDGE)
        m.box(x,17,109,10,45,5,DARK,"metal")
        m.post(x,0,40,2,67,SILVER,"metal","sensor")
        m.post(x,0,98,5,17,accent,"enamel","sensor")
        m.post(x,0,115,5.5,6,GOLD,"alloy","sensor")
    return m


def assembly(spec,accent):
    """Compose a different, explicitly described apparatus from neutral primitives."""
    m=Model()
    if "view" in spec:
        az,el=map(radians,spec["view"])
        m.eye=(sin(az)*cos(el),-cos(az)*cos(el),sin(el))
    for i,part in enumerate(spec["parts"]):
        x,y,z=part["at"]
        shade=part.get("color",[DARK,SILVER,accent,GOLD,PALE,EDGE][i%6])
        finish=part.get("finish","matte")
        tag=str(i)
        if part.get("name"):
            m.tag(tag,part["name"],part.get("detail",""))
        if part["shape"]=="box":
            m.box(x,y,z,*part["size"],shade,finish,tag,radius=part.get("radius",0),
                  angle=part.get("angle",0),notch=part.get("notch"))
        else:
            m.post(x,y,z,*part["size"],shade,finish,tag,axis=part.get("axis",2),
                   bore=part.get("bore",0),cut=part.get("cut",False))
    return m


SCENES={"laminate":section,"tube":section,"camera":camera,"instrument":instrument,
        "conveyor":conveyor,"compression":mechanics,"bending":mechanics,
        "impact":mechanics,"thermal":thermal,"assembly":assembly}
