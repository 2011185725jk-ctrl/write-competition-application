"""Materialize concept figures independently from third-party or participant originals."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from auto_illustrate import illustrate
from document_style import choices
from figure_plan import plan,description
from original_graphics import FigureError, KINDS, generate, validate


def allocate(spec,images,layout,rules):
    """A team's own authorized images take priority over sketches and generic backgrounds."""
    limit=layout.get("max_figures",6)
    manual=sum(2 if b.get("type")=="figure_pair" else 1 for b in spec["blocks"]
               if b.get("type") in {"diagram","figure_pair","figure"})
    if rules.get("allow_images") is False or rules.get("locked_layout") or spec.get("template_fill"):
        limit=0
    elif "max_figures" in rules:
        limit=min(limit,max(0,rules["max_figures"]-manual))
    layout={**layout,"max_figures":limit}
    numbered=deepcopy(spec)
    for i,b in enumerate(numbered["blocks"]):
        b["_source_index"]=i
    local=[r for r in images if r.get("usage")=="project"]
    other=[r for r in images if r.get("usage")!="project"]
    result,first=illustrate(numbered,local,layout)
    numbering=[b.get("_source_index") for b in result["blocks"]]
    result,originals,notes=plan(result,{**layout,"max_figures":limit-len(first)},rules)
    for r in originals:
        r["after_block"]=numbering[r["after_block"]]
    for r in notes:
        r["block"]=numbering[r["block"]]
    numbering=[b.get("_source_index") for b in result["blocks"]]
    result,last=illustrate(result,other,{**layout,"max_figures":limit-len(first)-len(originals)})
    for r in last:
        r["after_block"]=numbering[r["after_block"]]
    for b in result["blocks"]:
        b.pop("_source_index",None)
    result["auto_visuals"]=False  # replay only the reviewed figure recipes
    return result,sorted(first+last,key=lambda r:r["after_block"]),originals,notes


def materialize(result,originals,notes,out):
    """Render once, keeping portable recipes and editable manuscript text separate."""
    theme=choices(result)["palette"]
    candidates={r["id"]:r for r in originals}
    saved=[]
    blocks=[]
    placed=0
    for i,b in enumerate(result["blocks"]):
        diagram=b.get("spec",{})
        if b.get("type")!="diagram" or diagram.get("kind") not in KINDS:
            blocks.append(b)
            continue
        record=candidates.get(b.get("id"))
        recipe={**diagram,"theme":theme}
        preferred=result.get("heading_font")
        if preferred and re.fullmatch(r"[\w .-]{1,70}",preferred):
            recipe["font_family"]=preferred
        root=Path(out)/"figures"
        stem=f"{len(saved)+1:02d}-{diagram['kind']}"
        target=root/(stem+".png")
        try:
            recipe=validate(recipe)
            generate(recipe,target,theme)
        except FigureError as exc:
            if not record or record["input"]=="provided":
                raise
            notes.append({"block":record["after_block"],"reason":str(exc)})
            continue
        if not record:
            record={"id":b.get("id") or f"manual-{i}","input":"manual","usage":"schematic","kind":diagram["kind"],
                    "model":diagram["model"],"source":"project","section":"","after_block":None}
        else:
            placed+=1
            b["caption"]=re.sub(r"^(图|示意图|Figure|Illustration) \d+　",rf"\g<1> {placed}　",b["caption"])
        if any(row["id"]==record["id"] for row in saved):
            raise ValueError("Use distinct identifiers for manual diagrams")
        b["spec"]=recipe
        b.setdefault("alt",description(recipe))
        data=(json.dumps(recipe,ensure_ascii=False,indent=2)+"\n").encode()
        target.with_suffix(".json").write_bytes(data)
        with Image.open(target) as image:
            w,h=image.size
        entry={**record,"path":"figures/"+target.name,"recipe":"figures/"+stem+".json",
               "title":b.get("caption") or diagram.get("title") or diagram["model"],
               "alt":b.get("alt",""),"width":w,"height":h,"included":True,
               "format":"png","bytes":target.stat().st_size,
               "sha256":sha256(target.read_bytes()).hexdigest(),"recipe_sha256":sha256(data).hexdigest()}
        b["id"]=entry["id"]
        saved.append(entry)
        blocks.append(b)
    result["blocks"]=blocks
    return saved


def materialized_copy(result,assets):
    """Build from local PNGs, preserving diagram recipes in illustrated.json."""
    by_id={r["id"]:r for r in assets if r["included"]}
    paper=deepcopy(result)
    for b in paper["blocks"]:
        if b.get("type")=="diagram" and b.get("id") in by_id:
            b["type"]="figure"
            b["path"]=by_id[b["id"]]["path"]
    return paper


def _without(result,assets,spare_ids,reason):
    """Preserve the user's own images, titles, numbers and paragraphs unchanged."""
    draft=deepcopy(result)
    copies=deepcopy(assets)
    draft["blocks"]=[b for b in draft["blocks"] if not (b.get("type")=="diagram" and b.get("id") in spare_ids)]
    by_id={}
    for row in copies:
        if row["id"] in spare_ids:
            row.update(included=False,spare_reason=reason)
        elif row["included"] and row["input"]!="manual":
            by_id[row["id"]]=row
    for n,b in enumerate((b for b in draft["blocks"] if b.get("type")=="diagram" and b.get("id") in by_id),1):
        b["caption"]=re.sub(r"^(图|示意图|Figure|Illustration) \d+　",rf"\g<1> {n}　",b["caption"])
        by_id[b["id"]]["title"]=b["caption"]
    return draft,copies


def _tail(doc):
    """A short last paragraph page, excluding running heads, footers and full-page graphics."""
    if len(doc)<2:
        return False
    page=doc[-1]
    h=page.rect.height
    boxes=[box for box in page.get_text("blocks") if box[1]>.061*h and box[1]<.93*h]
    return not page.get_image_info() and max((box[3] for box in boxes),default=0)<h*.35


def _compact(result,assets,hard):
    """Try a smaller pair of large drawings; text and page geometry are invariant."""
    draft=deepcopy(result)
    copies=deepcopy(assets)
    records={r["id"]:r for r in copies if r["input"]=="inferred" and r["included"]}
    resized=0
    for block in reversed(draft["blocks"]):
        if block.get("type")=="page_break" and not hard:
            break
        if block.get("type")!="diagram" or block.get("id") not in records:
            continue
        row=records[block["id"]]
        width=block.get("width_cm",0)
        if width<14.6 or row.get("height_cm",0)<5:
            continue
        new=round(max(13.8,width*.86),2)
        block["width_cm"]=new
        row.update(width_cm=new,height_cm=round(row["height_cm"]*new/width,2),
                   effective_ppi=int(row["effective_ppi"]*width/new),adjusted_for_pagination=True)
        resized+=1
        if not hard and resized>=2:
            break
    return (draft,copies) if resized else None


def fit_pages(result,assets,out,maximum,build,export,tidy=True):
    """Keep the exact proof pair that passed inspection. Never shrink the manuscript text.

    A soft edit is kept only when a whole short tail disappears. With a supplied
    hard page limit, keep the best proof with the fewest illustrations removed.
    """
    import pymupdf
    removable=[r for r in assets if r["input"]=="inferred"]
    if not removable or (not maximum and not tidy):
        return [],False
    with TemporaryDirectory(dir=out) as temp:
        best=None
        def try_proof(draft,records,idx):
            nonlocal best
            proof=Path(temp)/f"draft-{idx}.docx"
            pdf=proof.with_suffix(".pdf")
            build(materialized_copy(draft,records),proof,out)
            if not export(proof,pdf):
                return None
            with pymupdf.open(pdf) as doc:
                size=len(doc)
                orphan=_tail(doc)
            if not best or size<best[0]:
                best=(size,draft,records,proof,pdf)
            return orphan
        orphan=try_proof(result,assets,0)
        if best is None:
            return [],False
        hard=maximum and best[0]>maximum
        if hard or (orphan and tidy):
            compact=_compact(result,assets,hard)
            if compact:
                original_count=best[0]
                try_proof(*compact,"small")
                if best[0]<original_count:
                    hard=maximum and best[0]>maximum
                    orphan=False
        if hard or (orphan and tidy):
            # A flow often duplicates an explicit sequence. Keep a unique
            # technical section or experiment illustration ahead of that.
            ranks={"sequence":0,"comparison":1,"paired":2}
            order=sorted(removable,key=lambda r:(ranks.get(r["model"],3),-r["after_block"]))
            if not hard:
                last_break=max((i for i,b in enumerate(result["blocks"]) if b.get("type")=="page_break"),default=-1)
                candidates={b.get("id") for b in result["blocks"][last_break+1:] if b.get("type")=="diagram"}
                order=[r for r in order if r["id"] in candidates and r["model"]=="sequence"][:1]
            dropped=set()
            for i,row in enumerate(order,1):
                dropped.add(row["id"])
                candidate,records=_without(result,assets,dropped,"page_limit" if hard else "short_tail")
                if try_proof(candidate,records,i) is None or not hard or best[0]<=maximum:
                    break
        _,selected,records,proof,pdf=best
        if selected is not result:
            result.update(selected)
            assets[:]=records
        proof.replace(Path(out)/"draft.docx")
        pdf.replace(Path(out)/"draft.pdf")
    return [{"block":row["after_block"],"reason":row["spare_reason"]} for row in assets if not row["included"]],True
