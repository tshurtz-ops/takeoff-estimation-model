import pytest
from app.services.pricing import apply_reference


@pytest.mark.parametrize("category,label,unit,expected", [
    ("other", "Concrete slab", "CY", 165),
    ("drywall", "1/2 inch moisture resistant gypsum", "SF", .58),
    ("flooring", "Porcelain tile", "SF", 1.99),
    ("framing", "W8x18 beam", "LF", 15.75),
    ("framing", "Wide-flange A992 steel", "LB", .88),
    ("wall", "2x4 stud wall, 9 ft high, 16 in OC", "LF", 3.89),
    ("flooring", "Unspecified finish", "SF", None),
    ("annotation", "Concrete slab schedule", "EA", None),
])
def test_material_rate_and_billing_unit(category, label, unit, expected):
    item = dict(category=category, material_name=label, unit=unit, unit_price=0)
    apply_reference(item)
    assert item['unit'] == unit
    if expected is None:
        assert item['pricing_status'] in ('Pricing Required', 'Reference only')
    else:
        assert item['unit_price'] == expected
        assert item['pricing_source'].startswith('https://')

def test_reference_cost_override_and_reopen(client, monkeypatch):
    from app.schemas import QuantityAnalysis as AnalysisResult
    from app.services import ai_analysis
    from test_ai import result, uploaded

    project, sheet_id = uploaded(client)
    monkeypatch.setenv('RCD_LLM_API_KEY', 'test-key')
    monkeypatch.setattr(ai_analysis, 'request_analysis', lambda sheet,scope: AnalysisResult.model_validate(result() if scope=="doors and windows" else dict(result(),detected_items=result()["detected_items"][1:] if scope.startswith("ceilings") else [])))
    client.post(f'/api/sheets/{sheet_id}/analyze').raise_for_status()
    url = f"/api/projects/{project['id']}"
    saved = client.get(url).json()
    door = next(i for i in saved['items'] if i['category'] == 'door')
    assert door['pricing_status'].startswith('Estimated')
    assert saved['estimate']['grand_total'] == door['unit_price'] == 76.99
    assert saved['estimate']['pricing_required'] == 1
    client.patch(f"/api/takeoff/{door['id']}", json={'unit_price': 125, 'quantity': 3}).raise_for_status()
    edited = client.get(url).json()
    assert edited['estimate']['categories']['door'] == edited['estimate']['grand_total'] == 375
    assert next(i for i in edited['items'] if i['id'] == door['id'])['pricing_status'] == 'Manual'
