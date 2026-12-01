"""Generate distributable sample PDF and expected-result fixture from source geometry."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from app.database import init_db
from app.config import ROOT
from app.services.demo_data import make_pdf,seed_demo

if __name__=='__main__':
    init_db()
    make_pdf(ROOT/'sample_data'/'drawings'/'residential-example.pdf')
    expected=seed_demo(force=True)
    folder=ROOT/'sample_data'/'expected_results';folder.mkdir(parents=True,exist_ok=True)
    (folder/'takeoff.json').write_text(json.dumps(expected,indent=2),encoding='utf-8')
    print(f'Generated vector PDF and {len(expected)} expected records.')
