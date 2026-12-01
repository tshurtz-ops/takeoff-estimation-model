"""The plan, overlays and deterministic quantities all share this source geometry."""
import json
import math
from pathlib import Path
import pymupdf as fitz
from ..database import db, put, get, now
from ..config import DATA_DIR, ROOT
from .measurement import length, area

W, H, PPF = 1040, 820, 18  # PDF points per real foot, explicit synthetic drawing scale
ROOMS = [
    ('Bedroom 01', (140,150,380,366)), ('Bedroom 02', (380,150,620,366)),
    ('Bedroom 03', (620,150,860,366)), ('Living / Dining', (140,366,500,690)),
    ('Kitchen', (500,474,716,690)), ('Hall', (500,366,716,474)),
    ('Bath 01', (716,366,860,528)), ('Bath 02', (716,528,860,690)),
]
WALLS = [
    ('Exterior · North', [(140,150),(860,150)]),
    ('Exterior · East', [(860,150),(860,690)]),
    ('Exterior · South', [(860,690),(140,690)]),
    ('Exterior · West', [(140,690),(140,150)]),
    ('Partition · Bedrooms', [(140,366),(860,366)]),
    ('Partition · Bedroom 01 / 02', [(380,150),(380,366)]),
    ('Partition · Bedroom 02 / 03', [(620,150),(620,366)]),
    ('Partition · Living / Kitchen', [(500,366),(500,690)]),
    ('Partition · Bathrooms', [(716,366),(716,690)]),
    ('Partition · Bath 01 / 02', [(716,528),(860,528)]),
]
# Six interior doors (three bedrooms, kitchen, two baths), one exterior entry.
DOORS = [(300,366,'h'),(540,366,'h'),(780,366,'h'),(500,550,'v'),(716,425,'v'),(716,610,'v')]
WINDOWS = [(240,150),(500,150),(740,150),(140,510),(300,690),(610,690)]

def pt(x,y):
    return {'x': x/W, 'y': y/H}

def line(points):
    return {'type':'line', 'points':[pt(*p) for p in points]}

def polygon(rect):
    x,y,r,b = rect
    return {'type':'polygon', 'points':[pt(x,y),pt(r,y),pt(r,b),pt(x,b)]}

def make_pdf(path: Path):
    doc = fitz.open()
    p = doc.new_page(width=W,height=H)
    ink = (.14,.19,.24)
    gray = (.45,.50,.55)
    def text(x,y,s,size=10,color=ink):
        p.insert_text((x,y),s,fontsize=size,color=color,fontname='hebo' if size>=14 else 'helv')
    p.draw_rect(fitz.Rect(35,35,1005,785),color=(.73,.77,.80),width=.7)
    text(65,72,'TIGER CONSTRUCTION',20)
    text(65,94,'RESIDENTIAL DESIGN  /  EXAMPLE DRAWING  /  NOT FOR CONSTRUCTION',9,gray)
    text(790,70,'A-101',22)
    text(790,90,'FLOOR PLAN',10)
    for name,rect in ROOMS:
        x,y,r,b = rect
        p.draw_rect(fitz.Rect(x,y,r,b),fill=(.982,.982,.975),color=None)
    for _,points in WALLS:
        p.draw_line(points[0],points[1],color=ink,width=6 if 'Exterior' in _ else 3)
    p.draw_line((500,474),(716,474),color=ink,width=2)
    # Door gaps, leaves and sampled quarter-circle swing arcs.
    for x,y,axis in DOORS + [(205,690,'h')]:
        span = 48
        a,b = ((x,y),(x+span,y)) if axis=='h' else ((x,y),(x,y+span))
        p.draw_line(a,b,color=(1,1,1),width=8)
        end = (x,y-span) if axis=='h' else (x+span,y)
        p.draw_line((x,y),end,color=ink,width=1)
        arc=[]
        for j in range(21):
            t=j*math.pi/40
            arc.append((x+span*math.cos(t),y-span*math.sin(t)) if axis=='h' else (x+span*math.sin(t),y+span*math.cos(t)))
        p.draw_polyline(arc,color=gray,width=.7)
    for x,y in WINDOWS:
        vertical = x==140
        p.draw_line((x,y-32) if vertical else (x-32,y),(x,y+32) if vertical else (x+32,y),color=(1,1,1),width=8)
        for off in (-3,0,3):
            p.draw_line((x+off,y-32) if vertical else (x-32,y+off),(x+off,y+32) if vertical else (x+32,y+off),color=ink,width=.8)
    for name,(x,y,r,b) in ROOMS:
        cx,cy = (x+r)/2,(y+b)/2
        text(cx-len(name)*2.8,cy,name.upper(),10)
        text(cx-29,cy+17,f'{(r-x)/PPF:.1f}\' x {(b-y)/PPF:.1f}\'',8,gray)
    # Kitchen casework and fixtures.
    for rect in [(515,625,690,676),(668,490,702,625)]:
        p.draw_rect(fitz.Rect(*rect),color=gray,width=.8)
    p.draw_rect(fitz.Rect(548,636,590,664),color=gray,width=.8)
    for x,y in [(750,390),(750,552)]:
        p.draw_rect(fitz.Rect(x,y,x+80,y+30),color=gray,width=.8)
        p.draw_oval(fitz.Rect(x+6,y+69,x+33,y+102),color=gray,width=.8)
        p.draw_rect(fitz.Rect(x+50,y+60,x+76,y+80),color=gray,width=.8)
    # Dimension lines refer to centerline geometry, also used by the takeoff.
    for a,b in [((140,122),(860,122)),((100,150),(100,690))]:
        p.draw_line(a,b,color=gray,width=.6)
        for x,y in (a,b):
            p.draw_line((x-4,y-4),(x+4,y+4),color=gray,width=.7)
    text(478,117,'40\'-0"',10)
    text(62,425,'30\'-0"',10)
    text(910,168,'N',12)
    p.draw_line((914,205),(914,178),color=ink,width=1)
    p.draw_polyline([(909,184),(914,176),(919,184)],color=ink,width=1)
    text(65,735,'01   GROUND FLOOR PLAN',14)
    text(65,755,'SYNTHETIC EXAMPLE  |  Dimensions measured to wall centerlines. Gross areas; no opening deductions.',8,gray)
    p.draw_line((686,735),(866,735),color=ink,width=2)
    for x in (686,776,866):
        p.draw_line((x,731),(x,739),color=ink,width=1)
    text(683,753,'0',8); text(770,753,'5',8); text(854,753,'10 ft',8)
    text(916,752,'A-101',10)
    path.parent.mkdir(parents=True,exist_ok=True)
    doc.save(path)
    doc.close()

def seed_demo(force=False):
    with db() as c:
        if get(c,'projects','example') and not force:
            return
        if force:
            c.execute('DELETE FROM projects WHERE id=?',('example',))
        project={'id':'example','name':'Residential Floor Plan — Example Takeoff','description':'Three bedrooms · Two bathrooms · 1,200 SF gross footprint','is_example':True,'contingency_percent':5,'created_at':now(),'updated_at':now()}
        put(c,'projects',project)
        folder=DATA_DIR/'example'
        path=folder/'residential-example.pdf'
        if not path.exists():
            make_pdf(path)
        sheet={'id':'example-a101','project_id':'example','label':'A-101 · Ground Floor','filename':path.name,'pdf_path':str(path),'page_number':0,'width':W,'height':H,'calibration':{'start':pt(140,150),'end':pt(860,150),'distance':40,'unit':'ft','feet_per_point':1/PPF},'analysis_status':'example','embedded_text':'Synthetic example drawing; prevalidated source geometry.'}
        put(c,'sheets',sheet)
        fixture={}
        def item(name,cat,qty,unit,price,geom,**extra):
            id=f'example-{len(fixture)+1:02}'
            record={'id':id,'project_id':'example','sheet_id':sheet['id'],'material_name':name,'category':cat,'description':'Synthetic example source geometry','quantity':round(qty,4),'unit':unit,'unit_price':price,'waste_percent':0,'geometry':geom,'source_type':'example','confidence':None,'review_status':'Reviewed','notes':'Prevalidated example; gross centerline quantities. Illustrative demo pricing.','measurement':None,'created_at':now(),'updated_at':now(),**extra}
            put(c,'items',record)
            fixture[id]={'material_name':name,'quantity':record['quantity'],'unit':unit}
            return id
        for name,points in WALLS:
            geom=line(points)
            item(name,'wall',length(geom,W,H,1/PPF),'LF',4.25,geom,measurement='length')
        item('Interior doors · 6 locations','door',len(DOORS),'EA',185,{'type':'line','points':[pt(x,y) for x,y,_ in DOORS]},notes='Six interior door symbols. Connected overlay markers represent a count group, not measured length.')
        item('Exterior entry door','door',1,'EA',495,{'type':'point','point':pt(229,690)})
        item('Windows · 6 locations','window',len(WINDOWS),'EA',295,{'type':'line','points':[pt(x,y) for x,y in WINDOWS]},notes='Six window symbols. Verify type and specification; prices are illustrative.',review_status='Needs Review')
        for name,rect in ROOMS:
            geom=polygon(rect)
            item(f'{name} · Flooring','flooring',area(geom,W,H,1/PPF),'SF',3.2 if 'Bath' not in name else 5.5,geom,measurement='area',waste_percent=10,review_status='Needs Review' if name=='Kitchen' else 'Reviewed')
        parent='example-05'
        item('Bedroom partition · Gross drywall','drywall',40*8*2,'SF',.65,line(WALLS[4][1]),measurement='drywall',parent_id=parent,wall_height=8,finished_sides=2,opening_deduction=0,notes='Gross SF = parent wall length × 8 ft height × 2 finished sides. No opening deductions. Editable assumptions.',review_status='Needs Review')
        item('Bedroom partition · Basic studs','framing',math.ceil(40*12/16)+1,'EA',4.15,line(WALLS[4][1]),measurement='framing',parent_id=parent,stud_spacing=16,notes='Basic estimate = ceil(parent wall LF × 12 / 16 in spacing) + 1. Excludes corners, intersections and openings.',review_status='Needs Review')
        # Fixture artifacts are generated only by the explicit script, never during startup.
        return fixture
