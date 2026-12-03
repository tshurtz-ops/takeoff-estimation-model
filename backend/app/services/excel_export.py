import csv
from io import BytesIO, StringIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from ..database import now
from .estimating import priced, estimate

DISCLAIMER='Illustrative Demo Pricing — Not a Live Supplier Quote'
LIMITATIONS='Material estimate only; excludes labor, equipment, overhead and permits. AI findings require human review. Confidence is a heuristic. Rejected items are excluded from estimate totals.'
HEADERS=['Item ID','Material','Category','Quantity','Unit','Unit Price','Extended Cost','Waste %','Review Status','Source Page','Source Type','Notes','Pricing Status','Rate Basis','Reference URL','Catalog Version']

def safe(value):
    # Prevent spreadsheet formula injection in filenames, labels and notes.
    return "'"+value if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@','\t','\r')) else value

def rows(items,sheets):
    labels={s['id']:s['label'] for s in sheets}
    for item in items:
        i=priced(item)
        yield [safe(x) for x in [i['id'],i['material_name'],i['category'],i['quantity'],i['unit'],None if i.get('pricing_status') in ('Pricing Required','Reference only') else i['unit_price'],i['extended_cost'],i['waste_percent'],i['review_status'],labels.get(i['sheet_id'],''),i['source_type'],i.get('notes',''),i.get('pricing_status','Example' if i['source_type']=='example' else 'Manual'),i.get('pricing_basis',''),i.get('pricing_source'),i.get('pricing_version')]]

def workbook(project,items,sheets):
    wb=Workbook()
    summary=wb.active; summary.title='Project Summary'
    totals=estimate(project,items)
    summary.append(['TIGER CONSTRUCTION','MATERIAL ESTIMATE'])
    for row in [('Project',project['name']),('Export date',now()),('Drawing',', '.join(dict.fromkeys(s['filename'] for s in sheets))),('Analysis method','Prevalidated synthetic example' if project.get('is_example') else 'Manual and/or AI candidates; see item provenance'),('Calibration', '; '.join(f"{s['label']}: {'Calibrated' if s['calibration'] else 'Not calibrated'}" for s in sheets)),('Material subtotal',totals['subtotal']),('Contingency %',project.get('contingency_percent',0)),('Contingency',totals['contingency']),('Grand total',totals['grand_total']),('Pricing',DISCLAIMER if project.get('is_example') else 'Preliminary material rates. Verify against current supplier quotations. Totals exclude unresolved costs.'),('Scope',LIMITATIONS)]:
        summary.append([safe(x) for x in row])
    summary.append(['Items requiring pricing', totals['pricing_required']])
    summary.append(['Estimated rates awaiting quantities', totals['unmeasured_estimates']])
    for category, total in totals['categories'].items():
        summary.append([category + ' material subtotal', total])
    for name,data in [('Material Takeoff',items),('Review Flags',[i for i in items if i['review_status']=='Needs Review'])]:
        ws=wb.create_sheet(name); ws.append(HEADERS)
        for row in rows(data,sheets):
            ws.append(row)
        for row in ws.iter_rows(min_row=2):
            row[3].number_format='#,##0.00'
            for col in (5,6): row[col].number_format='"$"#,##0.00'
    assumptions=wb.create_sheet('Assumptions'); assumptions.append(['Assumption','Details'])
    assumptions.append(['Scope',LIMITATIONS])
    assumptions.append(['Pricing',DISCLAIMER if project.get('is_example') else 'Regional benchmarks and manual overrides. See per-row sources and assumptions.'])
    assumptions.append(['Quantity method','Length: page-space distance × feet per point. Area: shoelace area × scale squared. No AI bounding-box physical measurements.'])
    assumptions.append(['Waste','Adjusted quantity = base quantity × (1 + waste % / 100). See each item.'])
    for s in sheets:
        cal=s.get('calibration')
        assumptions.append([safe(s['label']),f"Calibration: {cal['distance']} {cal['unit']}; {cal['feet_per_point']:.8f} feet per PDF point" if cal else 'Not calibrated: physical measurements unavailable.'])
    for i in items:
        if i.get('measurement') in ('drywall','framing'):
            assumptions.append([safe(i['material_name']),f"Parent: {i.get('parent_id')}; height {i.get('wall_height','n/a')} ft; sides {i.get('finished_sides','n/a')}; opening deduction {i.get('opening_deduction',0)} SF; stud spacing {i.get('stud_spacing','n/a')} in. {i.get('notes','')}"])
    detail=wb["Material Takeoff"]
    for col, title in enumerate(["Location","Method","Measured inputs","Quantity status","Purchase quantity"],17):
        detail.cell(1,col,title)
    rooms=wb.create_sheet("Room Quantities")
    rooms.append(["Location","Material","Net quantity","Unit","Purchase quantity","Material cost"])
    groups={}
    for index,item in enumerate(items,2):
        calc=item.get("calculation") or {}
        location=calc.get("location") or "Unassigned"
        detail.cell(index,17,safe(location))
        detail.cell(index,18,safe(calc.get("formula",calc.get("method",""))))
        detail.cell(index,19,safe(", ".join(f"{k}={v}" for k,v in calc.get("inputs",{}).items())))
        detail.cell(index,20,safe(calc.get("status",item["review_status"])))
        detail.cell(index,21,f"=D{index}*(1+H{index}/100)")
        detail.cell(index,7).value=f'=IF(OR(I{index}="Rejected",F{index}=""),0,ROUND(U{index}*F{index},2))'
        if item["review_status"]=="Rejected": continue
        if calc:
            assumptions.append([safe(item["material_name"]),safe(f"{location} · {calc['status']} · {calc.get('formula','')} · defaults {calc.get('assumptions',{})} · {calc.get('source','')}")])
        source="'Material Takeoff'!"
        rooms.append([safe(location),safe(item["material_name"]),f"={source}D{index}",item["unit"],f"={source}U{index}",f"={source}G{index}"])
        groups.setdefault((item["category"],item["material_name"].strip().casefold(),item["unit"]),[]).append(index)
    consolidated=wb.create_sheet("Consolidated Materials")
    consolidated.append(["Category","Material","Unit","Net quantity","Purchase quantity","Material cost"])
    for (category,name,unit),indices in sorted(groups.items()):
        totals=["="+"+".join(f"'Material Takeoff'!{col}{n}" for n in indices) for col in ("D","U","G")]
        consolidated.append([safe(category),safe(name),unit,*totals])
    summary["B7"]="=SUM('Material Takeoff'!G:G)"
    summary["B9"]="=ROUND(B7*B8/100,2)"
    summary["B10"]="=B7+B9"
    for n,category in enumerate(estimate(project,items)["categories"],15):
        summary.cell(n,2).value=f"""=SUMIF('Material Takeoff'!C:C,"{category}",'Material Takeoff'!G:G)"""
    for ws in wb:
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
        ws.sheet_view.showGridLines=False
        for cell in ws[1]:
            cell.fill=PatternFill('solid',fgColor='142033');cell.font=Font(color='FFFFFF',bold=True);cell.alignment=Alignment(vertical='center')
        ws.row_dimensions[1].height=30
        for col in range(1,ws.max_column+1):
            width=42 if col==2 else 22
            if ws.title in ('Material Takeoff','Review Flags') and col==12: width=75
            ws.column_dimensions[get_column_letter(col)].width=width
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment=Alignment(vertical='top',wrap_text=True)
                if cell.row%2==0: cell.fill=PatternFill('solid',fgColor='F3F6FA')
    summary.column_dimensions['B'].width=105
    assumptions.column_dimensions['B'].width=105
    for n in (7,9,10): summary.cell(n,2).number_format='"$"#,##0.00'
    out=BytesIO();wb.save(out);return out.getvalue()

def csv_export(items,sheets):
    out=StringIO();writer=csv.writer(out);writer.writerow(HEADERS);writer.writerows(rows(items,sheets));return '\ufeff'+out.getvalue()
