"""Run a real upload-to-export check in disposable local storage."""
import io
import os
import sys
import tempfile
from pathlib import Path

root = Path.cwd()
sys.path.insert(0, str(root / "backend"))

with tempfile.TemporaryDirectory(prefix="tiger-showcase-") as data:
    os.environ["TIGER_DATA_DIR"] = data
    from fastapi.testclient import TestClient
    from openpyxl import load_workbook
    from app.main import app

    with TestClient(app) as client:
        project = client.post("/api/projects", json={"name": "Showcase verification"})
        project.raise_for_status()
        project_id = project.json()["id"]
        drawing = Path(sys.argv[1])
        with drawing.open("rb") as f:
            uploaded = client.post(
                f"/api/projects/{project_id}/drawings",
                files={"file": (drawing.name, f, "application/pdf")},
            )
        uploaded.raise_for_status()
        sheet_id = uploaded.json()["sheets"][0]["id"]
        response = client.post(f"/api/sheets/{sheet_id}/analyze")
        response.raise_for_status()
        job = client.get(f"/api/analysis/{response.json()['id']}").json()
        if job["status"] != "completed":
            raise RuntimeError(f"Analysis did not complete: {job['status']}: {job.get('error')}")
        items = client.get(f"/api/projects/{project_id}").json()["items"]
        from collections import defaultdict
        quantities=defaultdict(float)
        for item in items:
            group=item["material_name"] if item["category"]=="flooring" else item["category"]
            quantities[group,item["unit"]]+=item["quantity"]
        print(ascii(dict(quantities)),flush=True)
        print("Incomplete",sum(i["calculation"]["status"].startswith("Incomplete") for i in items),flush=True)
        measured=next(i for i in items if i["calculation"]["method"]=="area" and i["quantity"]>0)
        updated=client.patch(f"/api/takeoff/{measured['id']}",json={"calculation_inputs":{"length":"10 ft","width":"12 ft"},"waste_percent":10,"unit_price":4})
        updated.raise_for_status()
        assert updated.json()["extended_cost"]==528
        saved=client.get(f"/api/projects/{project_id}").json()
        assert next(i for i in saved["items"] if i["id"]==measured["id"])["quantity"]==120
        exported=client.get(f"/api/projects/{project_id}/export/xlsx")
        exported.raise_for_status()
        wb=load_workbook(io.BytesIO(exported.content))
        assert {"Room Quantities","Consolidated Materials","Assumptions"}<=set(wb.sheetnames)
        assert wb["Project Summary"]["B10"].data_type=="f"
        print("PASS: live upload, calculations, review edit, cost, persistence and Excel export",flush=True)
