"""Read an authorized local Word manuscript. Default: separate drawings only.

With --free-layout, add inline figures to an editable, single-section copy.
No source text, document properties, margins, headers or other files are replaced.
This does not anonymize a document. Do not run it on third-party submissions.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED

if __name__=="__main__" and sys.platform=="win32" and sys.path[:1]==[""]:
    sys.path[0]=str(Path(__file__).resolve().parent)

from docx import Document
from docx.oxml.ns import qn
from lxml import etree as ET
from build_docx import render_figures, THEMES
from document_style import choices, STYLES
from figure_export import fit_pages, materialize, materialized_copy
from figure_plan import plan
from material_download import _office
from material_index import write_index

MAIN="word/document.xml"
RELS="word/_rels/document.xml.rels"
TYPES="[Content_Types].xml"
IMAGE_REL="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"


def parse(source):
    return ET.fromstring(source,ET.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))


def xml(element):
    return ET.tostring(element,encoding="UTF-8",standalone=True,xml_declaration=True)


def w(local):
    return qn("w:"+local)


def visible(node):
    return "".join(child.text or "" if child.tag==w("t") else " "
                   for child in node.iter() if child.tag in (w("t"),w("tab"),w("br"))).strip()


def project(data,editable):
    if _office(data)["format"]!="docx":
        raise ValueError("Use a standard DOCX manuscript")
    with ZipFile(BytesIO(data)) as z:
        if any(n.lower().startswith("_xmlsignatures/") for n in z.namelist()) or RELS not in z.namelist():
            raise ValueError("Signed or nonstandard documents are unsupported")
        if any(n.startswith("word/comments") for n in z.namelist()):
            raise ValueError("Use a reviewed copy without comments or tracked changes")
        settings=parse(z.read("word/settings.xml")) if "word/settings.xml" in z.namelist() else []
        if any(s.tag in {w("documentProtection"),w("writeProtection"),w("trackRevisions")} for s in settings):
            raise ValueError("Do not illustrate a protected or tracked form")
        styles=parse(z.read("word/styles.xml")) if "word/styles.xml" in z.namelist() else []
        hidden=set()
        headings={}
        for style in styles:
            sid=style.get(w("styleId"),"")
            name=style.find(w("name"))
            value=name.get(w("val"),"") if name is not None else ""
            if style.find(".//"+w("vanish")) is not None:
                hidden.add(sid)
            match=re.fullmatch(r"(?:heading|标题)\s*([1-3])",value,re.I)
            if match:
                headings[sid]=int(match[1])
            elif value.lower() in ("title","标题"):
                headings[sid]=1
        tree=parse(z.read(MAIN))
    body=tree.find(w("body"))
    reject=("sdt","ins","del","moveFrom","moveTo","altChunk","object","subDoc","vanish","webHidden","commentRangeStart")
    if body is None or any(body.find(".//"+w(item)) is not None for item in reject):
        raise ValueError("Use plain reviewed paragraphs without protected controls, hidden text or revisions")
    if hidden and any(node.get(w("val")) in hidden for node in body.iter() if node.tag in (w("rStyle"),w("pStyle"))):
        raise ValueError("Document uses a hidden style")
    sections=list(body.iter(w("sectPr")))
    width,height=15.2,9.8
    if editable:
        if len(sections)!=1:
            raise ValueError("For sections with different layouts, use the standalone figure pack")
        cols=sections[0].find(w("cols"))
        if cols is not None and (cols.get(w("num"),"1")!="1" or len(cols)>1):
            raise ValueError("Use standalone figures in a multi-column document")
        page=sections[0].find(w("pgSz"))
        margins=sections[0].find(w("pgMar"))
        if page is None or margins is None:
            raise ValueError("Check paper size and margins before inserting illustrations")
        def area(axis,first,second):
            return (int(page.get(w(axis)))-int(margins.get(w(first)))-int(margins.get(w(second))))*2.54/1440
        width=min(15.45,area("w","left","right")*.94)
        height=min(10,area("h","top","bottom")-3)
        if width<11.8 or height<5:
            raise ValueError("No clear figure area. Use a standalone pack instead.")
    blocks=[]
    for pos,node in enumerate(body):
        row={"_anchor":pos}
        drawings=len(list(node.iter(w("drawing"))))+len(list(node.iter(w("pict"))))
        if drawings:
            blocks.extend([{**row,"type":"figure"} for _ in range(drawings)])
            continue
        if node.tag==w("p"):
            if any(node.find(".//"+w(name)) is not None for name in ("fldSimple","instrText","fldChar","hyperlink")):
                blocks.append({**row,"type":"paragraph","illustrate":False})
                continue
            text=visible(node)
            if not text:
                continue
            style=node.find("./"+w("pPr")+"/"+w("pStyle"))
            level=headings.get(style.get(w("val"))) if style is not None else None
            kind="heading"+str(level) if level else "paragraph"
            blocks.append({**row,"type":kind,"text":text})
        elif node.tag==w("tbl"):
            if any(node.find(".//"+w(name)) is not None for name in ("tbl","gridSpan","vMerge","instrText","fldSimple","hyperlink")):
                continue
            rows=[[visible(cell) for cell in tr.findall(w("tc"))] for tr in node.findall(w("tr"))]
            if 3<=len(rows)<=8 and len(rows[0]) in (2,3) and all(len(r)==len(rows[0]) for r in rows):
                blocks.append({**row,"type":"table","headers":rows[0],"rows":rows[1:]})
    return {"blocks":blocks,"max_image_px":2400},{"width_cm":width,"max_height_cm":height}


def append_drawings(data,spec,out,root):
    """Repackage only the main body, its relationships, image type and new media."""
    from docx.shared import Cm
    scratch=Document()
    scratch.sections[0].page_height=Cm(29.7)
    theme=THEMES[spec["document_style"]]
    font=STYLES[spec["document_style"]]["heading"]
    with ZipFile(BytesIO(data)) as z:
        tree=parse(z.read(MAIN))
        body=tree.find(w("body"))
        anchors=list(body)
        rels=parse(z.read(RELS))
        types=parse(z.read(TYPES))
        used={r.get("Id") for r in rels}
        names={n.casefold() for n in z.namelist()}
        draw_id=max([0]+[int(n.get("id","0")) for n in tree.iter(qn("wp:docPr"))])
        media={}
        for block in spec["blocks"]:
            if block.get("type")!="figure" or not block.get("auto_figure"):
                continue
            draw_id+=1
            path=Path(root)/block["path"]
            content=path.read_bytes()
            key=hashlib.sha256(content).hexdigest()[:18]
            name="word/media/visual-"+key+".png"
            rid="rIdVisual"+key
            if name.casefold() in names or rid in used:
                raise ValueError("Drawing already exists. Keep the previous copy.")
            media[name]=content
            used.add(rid)
            names.add(name.casefold())
            ET.SubElement(rels,"{"+ET.QName(rels).namespace+"}Relationship",
                          Id=rid,Type=IMAGE_REL,Target=name[5:])
            start=len(scratch.paragraphs)
            render_figures(scratch,block,theme,font,16.3,root,2400)
            anchor=anchors[block["_anchor"]]
            for p in scratch.paragraphs[start:]:
                # Start with a fresh paragraph. Avoid inherited fixed-leading
                # lines clipping a new inline picture.
                if p._p.find(".//"+w("drawing")) is not None:
                    p.paragraph_format.line_spacing=1.0
                paragraph=deepcopy(p._p)
                for node in paragraph.iter(qn("a:blip")):
                    node.set(qn("r:embed"),rid)
                for node in paragraph.iter(qn("wp:docPr")):
                    node.set("id",str(draw_id))
                    node.set("name","Project illustration "+str(draw_id))
                anchor.addnext(paragraph)
                anchor=paragraph
        if not media:
            Path(out).write_bytes(data)
            return
        updates={MAIN:xml(tree),RELS:xml(rels)}
        png=[t for t in types if t.get("Extension","").casefold()=="png"]
        if any(t.get("ContentType")!="image/png" for t in png):
            raise ValueError("Invalid existing PNG declaration")
        if not png:
            default=ET.Element("{"+ET.QName(types).namespace+"}Default",Extension="png",ContentType="image/png")
            types.insert(0,default)
            updates[TYPES]=xml(types)
        with ZipFile(out,"x",ZIP_DEFLATED) as dest:
            for info in z.infolist():
                dest.writestr(info.filename,updates[info.filename] if info.filename in updates else z.read(info))
            for name,content in media.items():
                dest.writestr(name,content)


def run(path,out,editable=False,rules=None,render=True,style="auto"):
    from prepare_submission import audit_docx,export_pdf,preview,save
    path,out=Path(path),Path(out).resolve()
    if path.suffix.lower()!=".docx" or not path.is_file() or path.stat().st_size>25_000_000:
        raise ValueError("Use an authorized local DOCX, up to 25 MB")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError("Use a new or empty folder")
    if rules is None:
        rules={}
    if not isinstance(rules,dict) or set(rules)-{"max_figures","max_pages","min_ppi","allow_depth","allow_generated","allow_images","locked_layout","monochrome"}:
        raise ValueError("Use only supported drawing and layout restrictions")
    for k,v in rules.items():
        if k in ("max_figures","max_pages","min_ppi"):
            if type(v) is not int or v<(0 if k=="max_figures" else 1):
                raise ValueError("Expected a whole number for "+k)
        elif type(v) is not bool:
            raise ValueError("Expected a boolean for "+k)
    if rules.get("locked_layout") or (editable and not render and rules.get("max_pages")):
        raise ValueError("Keep locked templates intact. Page limits require a PDF proof.")
    data=path.read_bytes()
    spec,layout=project(data,editable)
    zh=any(re.search("[一-鿿]",str(b)) for b in spec["blocks"])
    spec["document_style"]=choices({**spec,"document_style":style},rules=rules)["name"]
    draft,records,notes=plan(spec,layout,rules)
    anchors={r["id"]:spec["blocks"][r["after_block"]]["_anchor"] for r in records}
    for b in draft["blocks"]:
        if b.get("auto_figure"):
            b["_anchor"]=anchors[b["id"]]
    out.mkdir(parents=True,exist_ok=True)
    assets=materialize(draft,records,notes,out)
    report={"language":"zh" if zh else "en","files":[],"issues":[],"placements":[],"outputs":["manifest.json"],
            "source_sha256":hashlib.sha256(data).hexdigest(),"generated_visuals":assets,"visual_notes":notes}
    if editable and assets:
        def write_copy(s,target,root):
            append_drawings(data,s,target,root)
        verified=False
        if render:
            extra,verified=fit_pages(draft,assets,out,rules.get("max_pages"),write_copy,export_pdf)
            notes.extend(extra)
        output=out/"draft.docx"
        if not verified:
            write_copy(materialized_copy(draft,assets),output,out)
        report["outputs"].append(output.name)
        report["docx_audit"]=audit_docx(output,20)
        report["placements"]=[r for r in assets if r["included"]]
        if render:
            preview(out,report,verified)
            pages=len(report.get("pages",[]))
            if not pages or pages>rules.get("max_pages",pages):
                report["incomplete"]=True
        if any(report.get(kind,{}).get("errors") for kind in ("pdf_audit","docx_audit")):
            report["incomplete"]=True
    else:
        for row in assets:
            row.update(included=False,spare_reason="pack")
    for row in assets:
        row["source_body_position"]=anchors[row["id"]]+1
    if path.read_bytes()!=data:
        raise ValueError("The source changed during review. Check the new version before use.")
    save(out/"manifest.json",report)
    write_index(out,report)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--free-layout",action="store_true",help="Add illustrations to a new editable copy")
    parser.add_argument("--no-pdf",action="store_true")
    parser.add_argument("--rules",type=Path,help="Local JSON with drawing and layout restrictions")
    parser.add_argument("--style",choices=("auto",*STYLES),default="auto")
    args=parser.parse_args()
    try:
        rules=json.loads(args.rules.read_text(encoding="utf-8-sig")) if args.rules else {}
        report=run(args.path,args.out,args.free_layout,rules,not args.no_pdf,args.style)
    except (OSError,TypeError,ValueError,KeyError,RuntimeError,BadZipFile,ET.XMLSyntaxError) as exc:
        parser.error(str(exc))
    print(json.dumps({"index":str(args.out/"index.html"),"originals":len(report["generated_visuals"]),
                      "placed":len(report["placements"]),"incomplete":report.get("incomplete",False)}))
    return 2 if report.get("incomplete") else 0


if __name__=="__main__":
    raise SystemExit(main())
