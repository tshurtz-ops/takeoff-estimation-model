import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
load_dotenv(BACKEND / '.env', override=True)
DATA_DIR = Path(os.getenv('TIGER_DATA_DIR', str(BACKEND / 'data'))).resolve()
DATA_DIR.mkdir(parents=True, exist_ok=True)
# Fixed routing: no public-provider or alternate-model fallback.
LLM_BASE_URL = 'https://llm.rcd.clemson.edu/v1'
MODEL = 'qwen3.8-27b-fp8'
MAX_BYTES = int(os.getenv('MAX_UPLOAD_MB', '30')) * 1024 * 1024

def api_key():
    return os.getenv('RCD_LLM_API_KEY', '').strip()
