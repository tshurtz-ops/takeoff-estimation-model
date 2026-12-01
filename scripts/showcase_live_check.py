"""Run a real upload-to-export check in disposable local storage."""
import io
import os
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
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
        drawing = root / "sample_data/drawings/residential-example.pdf"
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
        assert items and all(i["review_status"] == "Needs Review" for i in items)
        item = items[0]
        edited = client.patch(f"/api/takeoff/{item['id']}", json={"unit_price": 12.5})
        edited.raise_for_status()
        exported = client.get(f"/api/projects/{project_id}/export/xlsx")
        exported.raise_for_status()
        workbook = load_workbook(io.BytesIO(exported.content))
        rows = list(workbook["Material Takeoff"].iter_rows(min_row=2, values_only=True))
        row = next(r for r in rows if r[0] == item["id"])
        assert row[5] == 12.5
        print(f"PASS: upload, real analysis ({len(items)} candidates), review status, edit and Excel export")
