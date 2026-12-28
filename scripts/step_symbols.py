"""Small, original line drawings used only for unambiguous process steps."""
from __future__ import annotations

import re


TOPICS=(
    ("verify",r"核对|核验|复核|复查|校验|验收|确认|\b(?:check|review|inspect|verify|audit)\b"),
    ("calculate",r"计算|统计|估算|求解|核算|运算|\b(?:compute|calculate|estimate|solve)\b"),
    ("clock",r"计时|时长|时间|时刻|计秒|等候|静置|等候|\b(?:time|wait|timestamp)\b"),
    ("measure",r"厚度|位移|长度|宽度|测量|复测|量取|尺寸|\b(?:measure|dimension|thickness)\b"),
    ("interview",r"访谈|提问|沟通|回访|询问|\b(?:interview|ask|discuss)\b"),
    ("label",r"标记|贴签|标注|编号|编码|贴标|标签|\b(?:label|mark|tag|code)\b"),
    ("chart",r"画图|绘图|曲线|趋势|图表|可视化|作图|\b(?:plot|chart|graph)\b"),
    ("locate",r"地点|选址|位置|地址|点位|定位|\b(?:locate|location|site)\b"),
    ("record",r"登记|记录|整理|建档|问卷|清单|归档|采集|抽样|信息表|入库|\b(?:record|list|log|save|survey|sample)\b"),
    ("package",r"装箱|包裹|打包|包装|发货|寄送|运输|\b(?:pack|package|dispatch|ship)\b"),
    ("temperature",r"升温|降温|加热|温度|测温|冷却|\b(?:cool|heat|temperature)\b"),
    ("search",r"筛选|检索|查找|搜索|查阅|比对|\b(?:search|filter|find)\b"),
)


def symbol(phrase):
    return next((kind for kind,pattern in TOPICS if re.search(pattern,phrase,re.I)),None)


def paint(draw,kind,x,y,ink,color):
    """Draw a centered two-ink, approximately 115px wide symbol."""
    def line(*points,accent=False,width=8):
        draw.line([(x+i,y+j) for i,j in points],fill=color if accent else ink,width=width,joint="curve")

    def circle(u,v,r,accent=False,fill=None):
        draw.ellipse((x+u-r,y+v-r,x+u+r,y+v+r),fill=fill,outline=color if accent else ink,width=8)

    def box(u,v,w,h,accent=False,fill=None):
        draw.rounded_rectangle((x+u,y+v,x+w,y+h),radius=10,fill=fill,outline=color if accent else ink,width=7)

    if kind=="clock":
        circle(0,0,55)
        line((0,-34),(0,0),(27,16),accent=True)
        circle(0,0,6,True)
    elif kind=="verify":
        circle(0,0,53)
        line((-29,0),(-9,21),(32,-22),accent=True,width=10)
    elif kind=="record":
        box(-40,-48,40,54)
        box(-19,-57,19,-35,True,"white")
        for i in (-12,7,26):
            line((-22,i),(21 if i<20 else 5,i),width=6)
    elif kind=="measure":
        line((-54,-23),(54,-23),(54,23),(-54,23),(-54,-23))
        for i in range(-36,38,18):
            line((i,-20),(i,4 if i%36==0 else -5),accent=True,width=6)
    elif kind=="calculate":
        box(-42,-56,42,56)
        line((-26,-28),(25,-28),accent=True)
        for i in (-21,0,21):
            for j in (-2,24):
                circle(i,j,6)
    elif kind=="locate":
        draw.arc((x-43,y-53,x+43,y+33),150,390,fill=ink,width=8)
        line((-34,10),(0,53),(34,10))
        circle(0,-10,16,True)
    elif kind=="label":
        line((-48,-44),(0,-44),(52,6),(7,50),(-48,-3),(-48,-48))
        circle(-22,-20,10,True)
        line((5,20),(24,1),accent=True,width=6)
    elif kind=="interview":
        box(-54,-41,54,27)
        line((-25,28),(-25,50),(5,27))
        for i in (-25,0,25):
            circle(i,-8,5,True)
    elif kind=="chart":
        line((-50,-52),(-50,43),(56,43))
        line((-31,18),(-12,-13),(14,0),(47,-36),accent=True)
        for i,j in [(-31,18),(-12,-13),(14,0),(47,-36)]:
            circle(i,j,6,True)
    elif kind=="package":
        line((-48,-28),(0,-51),(48,-28),(48,27),(0,52),(-48,27),(-48,-30))
        line((-48,-28),(0,-3),(48,-28))
        line((0,-3),(0,49))
        line((-24,-40),(24,-15),(24,6),accent=True)
    elif kind=="temperature":
        line((-13,14),(-13,-48),(12,-48),(12,14))
        circle(0,29,23)
        line((0,30),(0,-16),accent=True)
        for j in (-39,-19,1):
            line((24,j),(41,j),width=5)
    elif kind=="search":
        circle(-9,-9,40)
        line((20,20),(51,51),accent=True,width=11)
