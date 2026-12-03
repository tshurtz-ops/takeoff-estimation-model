"""Read explicit adjacent room dimensions from searchable plan labels."""
import re
import pymupdf
from ..schemas import QuantityFinding
from .quantities import length

DIM = r"(?:\d+(?:\.\d+)?\s*(?:ft|feet|')(?:(?:\s*-?\s*)\d+(?:\s+\d+/\d+)?\s*(?:in|\"))?)"
SIZE = re.compile(rf"({DIM})\s*[x×]\s*({DIM})", re.I)
FINISH = re.compile(r"[A-Z][A-Z0-9.-]*\s*/\s*(.+)")
ROOM = re.compile(r"(?:\d+[A-Z]?\s+[A-Z]|[A-Z]{2})[A-Za-z0-9 /&.-]*$")
TAG = re.compile(r"([DW])[-.]?(\d{1,4})",re.I)

def read_plan_labels(sheet):
    with pymupdf.open(sheet["pdf_path"]) as doc:
        page=doc[sheet["page_number"]]
        width,height=page.rect.width,page.rect.height
        lines=[("".join(span["text"] for span in line["spans"]).strip(),line["bbox"])
               for block in page.get_text("dict")["blocks"] for line in block.get("lines",[])]
    findings=[]
    def add(category,label,location,method,inputs,unit,box,source,tag):
        x,y,r,b=box
        findings.append(QuantityFinding(category=category,label=label[:160],location=location,
            method=method,inputs=inputs,component_id=tag,quantity=1 if method=="count" else 0,
            unit=unit,confidence=1,reasoning_summary=source,evidence_type="extracted_annotation",
            geometry={"type":"box","min":{"x":max(0,x/width),"y":max(0,y/height)},
                      "max":{"x":min(1,r/width),"y":min(1,b/height)}}))
    for i,(text,box) in enumerate(lines):
        size=SIZE.fullmatch(text)
        if size and i and ROOM.fullmatch(lines[i-1][0]):
            room,rb=lines[i-1]
            if abs(rb[1]-box[1])>3*(rb[3]-rb[1]) or min(rb[2],box[2])<max(rb[0],box[0]): continue
            finish=None
            if i+1<len(lines):
                ft,fb=lines[i+1]
                if abs(fb[1]-box[1])<3*(box[3]-box[1]) and min(fb[2],box[2])>=max(fb[0],box[0]):
                    finish=FINISH.fullmatch(ft)
            try: length(size[1]);length(size[2])
            except ValueError: continue
            add("flooring" if finish else "room",finish[1] if finish else "Room floor area",room,
                "area",f"length={size[1]}|width={size[2]}","SF",rb,
                f"{sheet['label']} · {room} · {text}"+(f" · {finish[0]}" if finish else ""),room)
        tag=TAG.fullmatch(text)
        if not tag or sum(t==text for t,_ in lines)!=1: continue
        for spec,_ in lines:
            row=re.fullmatch(r"([DW])[-.]?(\d+)(?:\s*[-–]\s*([DW])?[-.]?(\d+))?\s+(.+)",spec,re.I)
            if not row or row[1]!=tag[1] or (row[3] and row[3]!=tag[1]): continue
            if int(row[2])<=int(tag[2])<=int(row[4] or row[2]):
                category="door" if tag[1].upper()=="D" else "window"
                if category not in row[5].lower(): continue
                add(category,row[5],text,"count","count=1","EA",box,f"{sheet['label']} · {text} · {spec}",text)
                break
    return findings
