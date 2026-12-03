import pytest
from app.services.quantities import calculate, length, recalculate
from app.services.estimating import priced

@pytest.mark.parametrize("method,inputs,expected",[
 ("area",dict(length="5",width="5"),(25,"SF")),
 ("area",dict(vertices="0,0;4,0;4,2;2,2;2,4;0,4"),(12,"SF")),
 ("surface",dict(length="10",width="12",height="8",openings_sf="21"),(331,"SF")),
 ("sheets",dict(length="10",width="12",sheet_length="8",sheet_width="4"),(4,"EA")),
 ("trim",dict(length="10",width="12",door_width="3"),(41,"LF")),
 ("volume",dict(length="20",width="30",thickness="6 in"),(11.1111,"CY")),
 ("studs",dict(length="36",spacing="16 in"),(28,"EA")),
 ("linear",dict(length="36",runs="3"),(108,"LF")),
 ("paint",dict(length="10",height="8",coats="2",coverage_sf_per_gal="400"),(.4,"GAL")),
])
def test_methods(method,inputs,expected):
    assert calculate(method,inputs)==expected

def test_lengths_and_missing():
    assert length("10 feet 6 inches")==10.5
    assert length("""10'-6 1/2\"""")==10+6.5/12
    item={"calculation":{"method":"area","inputs":{"width":"5"}}}
    recalculate(item)
    assert item["quantity"]==0 and "length" in item["calculation"]["status"]
    item["calculation"]["inputs"]["length"]="5"
    recalculate(item)
    assert priced(dict(item,waste_percent=10,unit_price=4))["extended_cost"]==110
def test_project_labels_are_counted_once_and_aggregated(client,monkeypatch):
    import io
    from pathlib import Path
    from openpyxl import load_workbook
    from app.schemas import QuantityAnalysis
    from app.services import ai_analysis
    from test_api import new_project
    root=Path(__file__).resolve().parents[2]
    drawing=next((root/"Final Showcase Demo Materials").glob("*Final Demo Drawing.pdf"))
    pid=new_project(client)["id"]
    monkeypatch.setenv("RCD_LLM_API_KEY","test-key")
    # Exercise only the PDF-label path using an empty extraction fixture.
    monkeypatch.setattr(ai_analysis,"request_analysis",lambda sheet,scope:QuantityAnalysis(
        drawing_type="plan",page_summary="",scale_candidates=[],detected_items=[],warnings=[]))
    with drawing.open("rb") as file:
        sheet=client.post(f"/api/projects/{pid}/drawings",files={"file":(drawing.name,file,"application/pdf")}).json()["sheets"][0]
    client.post(f"/api/sheets/{sheet['id']}/analyze").raise_for_status()
    project=client.get(f"/api/projects/{pid}").json()
    floors=[i for i in project["items"] if i["category"]=="flooring"]
    assert sum(i["quantity"] for i in floors)==864
    assert sum(i["quantity"] for i in project["items"] if i["category"]=="door")==4
    assert sum(i["quantity"] for i in project["items"] if i["category"]=="window")==5
    carpet=next(i for i in floors if i["material_name"]=="Carpet tile")
    edited=client.patch(f"/api/takeoff/{carpet['id']}",json={"calculation_inputs":{"length":"5","width":"5"},"waste_percent":10}).json()
    assert edited["adjusted_quantity"]==27.5 and edited["extended_cost"]==71.50
    workbook=load_workbook(io.BytesIO(client.get(f"/api/projects/{pid}/export/xlsx").content))
    carpet_rows=[r for r in workbook["Consolidated Materials"].values if r[1]=="carpet tile"]
    assert len(carpet_rows)==1 and "+" in carpet_rows[0][3]
