"""KOL Intelligence & ROI Engine - FastAPI server.

Run:  uvicorn main:app --port 8400
Then open http://localhost:8400  (serves the dashboard front-end + API)
"""
import json, os, datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from kol import db
from kol.taxonomy import VERTICALS
from kol import scoring

app = FastAPI(title="KOL Intelligence & ROI Engine", version="0.1.0")
app.add_middleware(CORSMiddleware,
    allow_origins=["https://web3growthlab.com", "http://localhost:8400", "http://127.0.0.1:8400",
                   "http://localhost:8080", "http://127.0.0.1:8080"],
    allow_methods=["*"], allow_headers=["*"])

db.init()

WEB_DIR = os.path.join(os.path.dirname(__file__), "web")

# ---------------- models ----------------
class VetRequest(BaseModel):
    handle: str
    target_verticals: list[str] | None = None
    source: str = "auto"          # auto | x_official | twitterapi_io
    max_posts: int = 200

class CampaignCreate(BaseModel):
    name: str
    vertical: str = "general"
    notes: str = ""

class PlacementCreate(BaseModel):
    handle: str
    cost_usd: float = 0
    deliverable: str = ""

class EventIn(BaseModel):
    ref_code: str
    kind: str   # click | signup | activation
    meta: str = ""

# ---------------- API ----------------
@app.get("/api/health")
def health():
    return {"ok": True, "claude": scoring.claude_available(),
            "x_official": bool(os.environ.get("X_BEARER_TOKEN")),
            "twitterapi_io": bool(os.environ.get("TWITTERAPI_IO_KEY"))}

@app.get("/api/verticals")
def verticals():
    return VERTICALS

@app.get("/api/kols")
def kols(vertical: str = "all", limit: int = 200):
    rows = db.list_kols(vertical, limit)
    for r in rows:
        r["verticals"] = json.loads(r["verticals"] or "[]")
        r["red_flags"] = json.loads(r["red_flags"] or "[]")
    return rows

@app.get("/api/kols/{handle}")
def kol_detail(handle: str):
    r = db.get_kol(handle)
    if not r:
        raise HTTPException(404, "not vetted yet")
    r["verticals"] = json.loads(r["verticals"] or "[]")
    r["red_flags"] = json.loads(r["red_flags"] or "[]")
    return r

@app.post("/api/vet")
def vet(req: VetRequest):
    handle = req.handle.lower().lstrip("@")
    source = req.source
    if source == "auto":
        source = "x_official" if os.environ.get("X_BEARER_TOKEN") else (
                 "twitterapi_io" if os.environ.get("TWITTERAPI_IO_KEY") else None)
    if not source:
        raise HTTPException(400, "No data source configured. Set X_BEARER_TOKEN or TWITTERAPI_IO_KEY, or import a CSV via scripts/import_csv.py")
    if source == "x_official":
        from kol.adapters import x_official as ad
        user = ad.fetch_user(handle)
        posts = ad.fetch_posts(user["id"], req.max_posts)
    else:
        from kol.adapters import twitterapi_io as ad
        user = ad.fetch_user(handle)
        posts = ad.fetch_posts(handle, req.max_posts)
    if not posts:
        raise HTTPException(404, "no posts returned")

    s = scoring.heuristic_scores(posts, user.get("followers", 0), req.target_verticals)
    ai = scoring.claude_analysis(handle, posts, s, req.target_verticals)
    summary, flags, brief = "", [], ""
    if ai:
        s["verticals"] = ai.get("verticals") or s["verticals"]
        summary = ai.get("summary", "")
        flags = ai.get("red_flags", [])
        brief = ai.get("outreach_brief", "")
    db.upsert_kol({
        "handle": handle, "display_name": user.get("display_name") or handle,
        "followers": user.get("followers", 0),
        "verticals": json.dumps(s["verticals"]),
        "composite_score": s["composite_score"], "engagement_auth": s["engagement_auth"],
        "niche_fit": s["niche_fit"], "shill_density": s["shill_density"],
        "cadence_per_week": s["cadence_per_week"], "avg_engagement_rate": s["avg_engagement_rate"],
        "ai_summary": summary, "red_flags": json.dumps(flags),
        "last_vetted_at": datetime.datetime.utcnow().isoformat(), "source": source,
    })
    return {"handle": handle, "scores": {k: v for k, v in s.items() if k != "metrics"},
            "summary": summary, "red_flags": flags, "outreach_brief": brief,
            "posts_analyzed": len(posts), "source": source}

@app.get("/api/campaigns")
def campaigns():
    return db.list_campaigns()

@app.post("/api/campaigns")
def create_campaign(c: CampaignCreate):
    cid = db.create_campaign(c.name, c.vertical, c.notes)
    return {"id": cid}

@app.post("/api/campaigns/{cid}/placements")
def add_placement(cid: int, p: PlacementCreate):
    code = db.add_placement(cid, p.handle, p.cost_usd, p.deliverable)
    return {"ref_code": code, "ref_url": f"/r/{code}"}

@app.get("/api/roi")
def roi(campaign_id: int | None = None):
    return db.campaign_roi(campaign_id)

@app.post("/api/events")
def event(e: EventIn):
    db.record_event(e.ref_code, e.kind, e.meta)
    return {"ok": True}

@app.get("/r/{code}")
def ref_redirect(code: str, request: Request):
    """KOL ref link: logs a click then redirects to DESTINATION_URL."""
    try:
        db.record_event(code, "click", request.headers.get("user-agent", "")[:200])
    except Exception:
        pass
    return RedirectResponse(os.environ.get("DESTINATION_URL", "https://web3growthlab.com"))

# ---------------- front-end ----------------
app.mount("/assets", StaticFiles(directory=os.path.join(WEB_DIR, "assets")), name="assets") if os.path.isdir(os.path.join(WEB_DIR, "assets")) else None

@app.get("/")
def index():
    return FileResponse(os.path.join(WEB_DIR, "index.html"))
