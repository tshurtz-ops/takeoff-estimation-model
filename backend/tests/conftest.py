import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import database,config
from app.main import app

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(database,'DB_PATH',tmp_path/'test.sqlite3')
    monkeypatch.setattr(config,'DATA_DIR',tmp_path)
    import app.services.demo_data as demo
    monkeypatch.setattr(demo,'DATA_DIR',tmp_path)
    monkeypatch.setenv('RCD_LLM_API_KEY','')
    with TestClient(app) as client:
        yield client
