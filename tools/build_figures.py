"""Rebuild the public figure gallery from repository-owned, fictional exercises only."""
from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pymupdf
from PIL import Image
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from original_graphics import draw
from prepare_submission import run
from figure_plan import plan
from prepare_submission import plain_blocks

EXAMPLES=ROOT/"examples"
OUT=ROOT/"docs"/"figures"


def recipe(name):
    return json.loads((EXAMPLES/name).read_text(encoding="utf-8"))


def text_figure(source,name):
    spec={"blocks":plain_blocks((EXAMPLES/source).read_text(encoding="utf-8"))}
    blocks,_,_=plan(spec)
    result,=[b["spec"] for b in blocks["blocks"] if b.get("type")=="diagram" and b["spec"]["model"]==name]
    return {**result,"theme":"scholar"}


def publish_plates():
    # Do not accept user-defined input paths, private figures or downloaded files.
    cases={
        "bearing":recipe("section-bearing.json"),
        "conveyor":recipe("inspection-station.json"),
        "thermal":text_figure("field-notes.md","thermal"),
        "queue":text_figure("queue-study.md","paired"),
    }
    for name,spec in cases.items():
        plate=draw(spec,spec["theme"])
        plate.save(OUT/(name+".webp"),quality=94,method=6)
        (OUT/(name+".json")).write_text(json.dumps(spec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")


def publish_proof(proof):
    # Used only for the reviewed synthetic engineering exercise.
    raw=recipe("illustrated-job.json")["project"]
    report=json.loads((proof/"manifest.json").read_text(encoding="utf-8"))
    result=json.loads((proof/"illustrated.json").read_text(encoding="utf-8"))
    if (report["files"] or report["issues"] or report.get("incomplete")
            or [r["model"] for r in report["generated_visuals"]]!=["instrument","laminate","compression","comparison"]
            or [b["text"] for b in result["blocks"] if "text" in b]!=[b["text"] for b in raw["blocks"] if "text" in b]):
        raise ValueError("Only the unmodified, local engineering exercise is eligible")
    word=proof/"draft.docx"
    doc=Document(word)
    if len(doc.inline_shapes)!=4 or doc.core_properties.author or doc.core_properties.last_modified_by:
        raise ValueError("Review the anonymous exercise")
    with ZipFile(word) as z:
        for n in z.namelist():
            if n.endswith((".rels",".xml")) and any(k in z.read(n) for k in (b"file://",b"Users/",b"Users\\",b'TargetMode="External"')):
                raise ValueError("Unexpected external file or link")
    pdf=proof/"draft.pdf"
    with pymupdf.open(pdf) as doc:
        if len(doc)!=3 or doc.metadata["author"] or any(p.get_links() or p.first_annot for p in doc):
            raise ValueError("Inspect all three sample pages and strip metadata")
        preview=pymupdf.open()
        spread=preview.new_page(width=1600,height=784)
        spread.draw_rect(spread.rect,fill=(.927,.939,.947),color=None)
        for n,page in enumerate(doc,1):
            pix=page.get_pixmap(matrix=pymupdf.Matrix(2.2,2.2))
            Image.frombytes("RGB",(pix.width,pix.height),pix.samples).save(OUT/f"page-{n}.webp",quality=94,method=6)
            x=26+(n-1)*523
            frame=pymupdf.Rect(x,34,x+502,745)
            spread.draw_rect(frame+(3,4,3,4),color=None,fill=(.84,.86,.88))
            spread.draw_rect(frame,color=(.82,.84,.85),width=.5,fill=(1,1,1))
            spread.show_pdf_page(frame,doc,n-1)
        spread.get_pixmap().save(OUT/"spread.png")
        preview.close()
    (OUT/"illustrated-example.docx").write_bytes(word.read_bytes())
    (OUT/"illustrated-example.pdf").write_bytes(pdf.read_bytes())


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    publish_plates()
    with TemporaryDirectory() as folder:
        result=Path(folder)/"demo"
        run(EXAMPLES/"illustrated-job.json",result,offline=True)
        publish_proof(result)
    print("Review the four figures and the three actual manuscript pages before publishing.")
