"""SQLite persistence layer for the KOL Intelligence & ROI Engine."""
import sqlite3, os, json, time, secrets
from contextlib import contextmanager

DB_PATH = os.environ.get("KOL_DB", os.path.join(os.path.dirname(__file__), "..", "data", "kol.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS kols (
  handle TEXT PRIMARY KEY,
  display_name TEXT,
  followers INTEGER,
  verticals TEXT,           -- json list, primary first
  composite_score REAL,     -- 0-100
  engagement_auth REAL,     -- 0-100 authenticity of engagement
  niche_fit REAL,           -- 0-100 vs requested vertical set
  shill_density REAL,       -- 0-100 (lower is better)
  cadence_per_week REAL,
  avg_engagement_rate REAL, -- engagements / views
  ai_summary TEXT,
  red_flags TEXT,           -- json list
  last_vetted_at TEXT,
  source TEXT DEFAULT 'manual'
);
CREATE TABLE IF NOT EXISTS posts (
  id TEXT PRIMARY KEY,
  handle TEXT,
  text TEXT,
  created_at TEXT,
  likes INTEGER, replies INTEGER, reposts INTEGER, views INTEGER,
  is_promo INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT, vertical TEXT, started_at TEXT,
  notes TEXT
);
CREATE TABLE IF NOT EXISTS placements (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  campaign_id INTEGER, handle TEXT,
  ref_code TEXT UNIQUE,
  cost_usd REAL DEFAULT 0,
  deliverable TEXT,
  clicks INTEGER DEFAULT 0,
  signups INTEGER DEFAULT 0,
  activations INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ref_code TEXT, kind TEXT,  -- click | signup | activation
  ts TEXT, meta TEXT
);
"""

@contextmanager
def conn():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init():
    with conn() as c:
        c.executescript(SCHEMA)

def upsert_kol(k: dict):
    with conn() as c:
        c.execute("""INSERT INTO kols (handle, display_name, followers, verticals, composite_score,
                     engagement_auth, niche_fit, shill_density, cadence_per_week, avg_engagement_rate,
                     ai_summary, red_flags, last_vetted_at, source)
                     VALUES (:handle,:display_name,:followers,:verticals,:composite_score,:engagement_auth,
                             :niche_fit,:shill_density,:cadence_per_week,:avg_engagement_rate,:ai_summary,
                             :red_flags,:last_vetted_at,:source)
                     ON CONFLICT(handle) DO UPDATE SET
                       display_name=excluded.display_name, followers=excluded.followers,
                       verticals=excluded.verticals, composite_score=excluded.composite_score,
                       engagement_auth=excluded.engagement_auth, niche_fit=excluded.niche_fit,
                       shill_density=excluded.shill_density, cadence_per_week=excluded.cadence_per_week,
                       avg_engagement_rate=excluded.avg_engagement_rate, ai_summary=excluded.ai_summary,
                       red_flags=excluded.red_flags, last_vetted_at=excluded.last_vetted_at,
                       source=excluded.source""", k)

def list_kols(vertical=None, limit=200):
    q = "SELECT * FROM kols"
    args = []
    if vertical and vertical != "all":
        q += " WHERE verticals LIKE ?"
        args.append(f'%"{vertical}"%')
    q += " ORDER BY composite_score DESC LIMIT ?"
    args.append(limit)
    with conn() as c:
        return [dict(r) for r in c.execute(q, args).fetchall()]

def get_kol(handle):
    with conn() as c:
        r = c.execute("SELECT * FROM kols WHERE handle = ?", (handle.lower().lstrip("@"),)).fetchone()
        return dict(r) if r else None

def new_ref_code():
    return secrets.token_urlsafe(5)

def create_campaign(name, vertical, notes=""):
    with conn() as c:
        cur = c.execute("INSERT INTO campaigns (name, vertical, started_at, notes) VALUES (?,?,datetime('now'),?)",
                        (name, vertical, notes))
        return cur.lastrowid

def add_placement(campaign_id, handle, cost_usd, deliverable):
    code = new_ref_code()
    with conn() as c:
        c.execute("INSERT INTO placements (campaign_id, handle, ref_code, cost_usd, deliverable) VALUES (?,?,?,?,?)",
                  (campaign_id, handle.lower().lstrip("@"), code, cost_usd, deliverable))
    return code

def record_event(ref_code, kind, meta=""):
    col = {"click": "clicks", "signup": "signups", "activation": "activations"}.get(kind)
    if not col:
        raise ValueError("kind must be click|signup|activation")
    with conn() as c:
        c.execute("INSERT INTO events (ref_code, kind, ts, meta) VALUES (?,?,datetime('now'),?)", (ref_code, kind, meta))
        c.execute(f"UPDATE placements SET {col} = {col} + 1 WHERE ref_code = ?", (ref_code,))

def campaign_roi(campaign_id=None):
    q = """SELECT p.*, c.name as campaign_name, c.vertical as campaign_vertical
           FROM placements p JOIN campaigns c ON c.id = p.campaign_id"""
    args = []
    if campaign_id:
        q += " WHERE p.campaign_id = ?"
        args.append(campaign_id)
    with conn() as c:
        rows = [dict(r) for r in c.execute(q, args).fetchall()]
    for r in rows:
        r["cac_signup"] = round(r["cost_usd"] / r["signups"], 2) if r["signups"] else None
        r["cac_activation"] = round(r["cost_usd"] / r["activations"], 2) if r["activations"] else None
        r["click_to_signup"] = round(r["signups"] / r["clicks"], 4) if r["clicks"] else None
    return rows

def list_campaigns():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM campaigns ORDER BY id DESC").fetchall()]
