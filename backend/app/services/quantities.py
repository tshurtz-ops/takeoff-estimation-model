"""Drawing quantities use explicit dimensions only. Length inputs default to feet."""
import math
import re
from fractions import Fraction

def length(value):
    text = str(value).strip().lower().replace("′", "'").replace("″", '"')
    pattern = r"(\d+(?:\.\d+)?)\s*(?:feet|foot|ft|')\s*-?\s*(.*)"
    feet = re.fullmatch(pattern, text)
    base = float(feet[1]) if feet else 0
    rest = feet[2] if feet else text
    if not rest:
        return base
    inches = re.fullmatch(r'(\d+(?:\.\d+)?(?:[ -]\d+/\d+)?|\d+/\d+)\s*(?:inches|inch|in|")', rest)
    if inches:
        return base + sum(float(Fraction(n)) for n in inches[1].replace("-", " ").split()) / 12
    if feet or not re.fullmatch(r"\d+(?:\.\d+)?", rest):
        raise ValueError("Use feet or explicit inch marks")
    return float(rest)

def calculate(method, inputs):
    def n(key, default=None):
        value = inputs.get(key, default)
        if value is None or value == "":
            raise ValueError("Missing " + key)
        if key in {"length","width","height","thickness","spacing","door_width","sheet_length","sheet_width"}:
            return length(value)
        number=float(value)
        if not math.isfinite(number) or number<0:
            raise ValueError("Check "+key)
        return number
    def perimeter():
        return 2*(n("length")+n("width"))
    def area():
        if "vertices" in inputs:
            pts = [tuple(length(v) for v in pair.split(",")) for pair in inputs["vertices"].split(";")]
            if len(pts)<3 or any(len(p)!=2 for p in pts):
                raise ValueError("Need three or more measured x,y vertices")
            return abs(sum(x*pts[(i+1)%len(pts)][1]-y*pts[(i+1)%len(pts)][0] for i,(x,y) in enumerate(pts)))/2
        return n("length")*n("width")
    def wall():
        run = n("length") if "width" not in inputs else perimeter()
        return (run*n("height")-n("openings_sf",0))*n("faces",1)
    if method=="area": q,u=area(),"SF"
    elif method=="surface": q,u=wall()*n("layers",1),"SF"
    elif method=="trim": q,u=perimeter()-n("door_width",0),"LF"
    elif method=="linear": q,u=n("length")*n("runs",1),"LF"
    elif method=="volume": q,u=area()*n("thickness")/27,"CY"
    elif method=="studs":
        spacing = inputs.get("spacing","")
        if not re.search(r'''[a-zA-Z'"′″]''', spacing):
            raise ValueError("Stud spacing needs an explicit unit")
        runs = inputs.get("lengths",inputs.get("length","")).split(",")
        q = sum(math.ceil(length(run)/n("spacing"))+1 for run in runs)+n("extra_studs",0)
        u = "EA"
    elif method=="paint": q,u=(wall()+n("ceiling_sf",0))*n("coats")/n("coverage_sf_per_gal"),"GAL"
    elif method=="sheets": q,u=math.ceil((wall()*n("layers",1) if "height" in inputs else area())/(n("sheet_width")*n("sheet_length"))),"EA"
    elif method=="count": q,u=n("count"),"EA"
    else: raise ValueError("Measurement or specification required")
    if not math.isfinite(q) or not 0<q<=1e9 or (u=="EA" and not float(q).is_integer()):
        raise ValueError("Check dimensions and deductions")
    return round(q,4),u

FORMULAS = {
    "area":"Length × width, or shoelace area of measured vertices",
    "surface":"(Wall run or room perimeter × height − openings per face) × faces × layers",
    "trim":"2 × (length + width) − door widths",
    "linear":"Length × number of runs",
    "volume":"Length × width × thickness in feet ÷ 27",
    "studs":"Sum of ceiling(run length ÷ spacing) + 1 per run, plus additional studs",
    "paint":"(Net wall surface + ceiling area) × coats ÷ coverage",
    "sheets":"Net surface ÷ sheet area, rounded up",
    "count":"Direct count of drawing occurrences",
}

def recalculate(item):
    calc=item["calculation"]
    calc["formula"]=FORMULAS.get(calc["method"],"Manual measurement required")
    try:
        item["quantity"],item["unit"]=calculate(calc["method"],calc["inputs"])
        defaults = {"surface":{"openings_sf":"0","faces":"1","layers":"1"},"trim":{"door_width":"0"},
                    "studs":{"extra_studs":"0"},"linear":{"runs":"1"},"paint":{"openings_sf":"0","faces":"1","ceiling_sf":"0"}}
        assumed = {k:v for k,v in defaults.get(calc["method"],{}).items() if k not in calc["inputs"]}
        calc["assumptions"] = assumed
        calc["status"]=("Estimated using defaults" if assumed else "Drawing count" if calc["method"]=="count" else "Calculated") + " — needs review"
    except (ValueError,ZeroDivisionError,OverflowError) as exc:
        item["quantity"]=0
        calc["status"]="Incomplete: "+str(exc)
