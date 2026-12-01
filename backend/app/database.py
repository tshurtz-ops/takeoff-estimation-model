import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4
from .config import DATA_DIR

DB_PATH = DATA_DIR / 'tiger.sqlite3'

def uid():
    return uuid4().hex

def now():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with db() as c:
        c.executescript('''
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sheets (id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS items (id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE, sheet_id TEXT NOT NULL REFERENCES sheets(id) ON DELETE CASCADE, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, sheet_id TEXT NOT NULL REFERENCES sheets(id) ON DELETE CASCADE, data TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_items_project ON items(project_id);
        CREATE INDEX IF NOT EXISTS idx_sheets_project ON sheets(project_id);
        CREATE INDEX IF NOT EXISTS idx_jobs_sheet ON jobs(sheet_id);
        ''')
        for row in c.execute('SELECT id,data FROM jobs').fetchall():
            job = json.loads(row['data'])
            if job['status'] in ('queued', 'running'):
                job.update(status='failed', error='Analysis interrupted by backend restart. Retry when ready.')
                put(c, 'jobs', job)
        for sheet in all_records(c, 'sheets'):
            if sheet.get('analysis_status') == 'running':
                sheet['analysis_status'] = 'failed'
                put(c, 'sheets', sheet)

def get(c, table, id):
    row = c.execute(f'SELECT data FROM {table} WHERE id=?', (id,)).fetchone()
    return json.loads(row['data']) if row else None

def all_records(c, table, field=None, value=None):
    query = f'SELECT data FROM {table}'
    rows = c.execute(query + (f' WHERE {field}=?' if field else ''), (value,) if field else ()).fetchall()
    return [json.loads(row['data']) for row in rows]

def put(c, table, data):
    keys = ['id']
    if table in ('sheets', 'items'):
        keys.append('project_id')
    if table in ('items', 'jobs'):
        keys.append('sheet_id')
    values = [data[k] for k in keys] + [json.dumps(data, allow_nan=False)]
    keys.append('data')
    c.execute(f"INSERT INTO {table} ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)}) ON CONFLICT(id) DO UPDATE SET data=excluded.data", values)
