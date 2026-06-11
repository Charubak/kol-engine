"""Heuristic scoring + optional Claude analysis chain.

Heuristics run on raw post/engagement data and always work (no API key needed).
If ANTHROPIC_API_KEY is set, the Claude chain refines niche classification,
writes the authenticity summary, lists red flags, and drafts an outreach brief.
"""
import json, math, os, re, statistics
from .taxonomy import VERTICALS, KEYWORDS

PROMO_PATTERNS = re.compile(
    r"(?i)\b(#ad|#sponsored|use code|sign up with|my link|partnered with|thrilled to partner|"
    r"giveaway|airdrop alert|presale|don.t miss|last chance|\d{1,3}x gem|moonshot)\b")

def classify_verticals(posts):
    """Keyword-frequency vertical classification. Returns ranked list."""
    text = " ".join(p.get("text", "").lower() for p in posts)
    scores = {}
    for v, kws in KEYWORDS.items():
        s = sum(text.count(k) for k in kws)
        if s:
            scores[v] = s
    ranked = sorted(scores, key=scores.get, reverse=True)
    return ranked[:3] if ranked else ["general"]

def engagement_metrics(posts):
    rates, reply_ratios, promo = [], [], 0
    for p in posts:
        views = p.get("views") or 0
        eng = (p.get("likes") or 0) + (p.get("replies") or 0) + (p.get("reposts") or 0)
        if views > 0:
            rates.append(eng / views)
        likes = p.get("likes") or 0
        if likes > 0:
            reply_ratios.append((p.get("replies") or 0) / likes)
        if p.get("is_promo") or PROMO_PATTERNS.search(p.get("text", "") or ""):
            promo += 1
    n = max(len(posts), 1)
    avg_rate = statistics.mean(rates) if rates else 0.0
    # consistency: highly volatile engagement often = bought engagement on flagship posts
    volatility = (statistics.pstdev(rates) / avg_rate) if rates and avg_rate else 0
    reply_ratio = statistics.mean(reply_ratios) if reply_ratios else 0
    return {
        "avg_engagement_rate": round(avg_rate, 5),
        "volatility": round(volatility, 3),
        "reply_ratio": round(reply_ratio, 4),   # healthy accounts get real replies
        "promo_share": round(promo / n, 3),
    }

def heuristic_scores(posts, followers, target_verticals=None):
    m = engagement_metrics(posts)
    verts = classify_verticals(posts)

    # Engagement authenticity, 0-100
    rate_score = min(m["avg_engagement_rate"] / 0.02, 1.0) * 55          # 2%+ eng/view is strong
    reply_score = min(m["reply_ratio"] / 0.08, 1.0) * 30                 # real conversation
    stability = max(0.0, 1.0 - min(m["volatility"] / 3.0, 1.0)) * 15    # stable > spiky
    engagement_auth = round(rate_score + reply_score + stability, 1)

    # Shill density, 0-100 (lower = better)
    shill = round(min(m["promo_share"] / 0.5, 1.0) * 100, 1)

    # Niche fit vs requested verticals
    if target_verticals:
        hits = len(set(verts) & set(target_verticals))
        niche = round(100 * hits / max(len(target_verticals[:3]), 1), 1) if hits else (30.0 if "general" in verts else 10.0)
    else:
        niche = 70.0 if verts != ["general"] else 40.0

    # Composite: authenticity 45%, niche 30%, low-shill 25%
    composite = round(0.45 * engagement_auth + 0.30 * niche + 0.25 * (100 - shill), 1)
    cadence = round(len(posts) / 4.0, 1)  # assuming ~28-day window
    return {
        "verticals": verts,
        "engagement_auth": engagement_auth,
        "niche_fit": niche,
        "shill_density": shill,
        "composite_score": composite,
        "cadence_per_week": cadence,
        "avg_engagement_rate": m["avg_engagement_rate"],
        "metrics": m,
    }

# ---------------- Claude chain (optional) ----------------

def claude_available():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))

def claude_analysis(handle, posts, scores, target_verticals=None, model=None):
    """Single batched Claude call: refine verticals, summary, red flags, outreach brief."""
    if not claude_available():
        return None
    import anthropic
    client = anthropic.Anthropic()
    model = model or os.environ.get("KOL_MODEL", "claude-sonnet-4-6")
    sample = "\n---\n".join((p.get("text") or "")[:400] for p in posts[:30])
    vert_list = ", ".join(f"{k} ({v})" for k, v in VERTICALS.items())
    prompt = f"""You are vetting the X (Twitter) account @{handle} as a potential paid KOL for Web3 marketing campaigns.

Heuristic metrics already computed: {json.dumps({k: v for k, v in scores.items() if k != 'metrics'})}

Recent post samples:
{sample}

Vertical taxonomy: {vert_list}
Target verticals for the campaign: {target_verticals or 'not specified'}

Return STRICT JSON with keys:
  verticals: up to 3 taxonomy slugs, best first
  summary: 3-4 sentence plain-English vetting summary (audience quality, what they actually talk about, paid-post behaviour)
  red_flags: list of short strings (empty list if none)
  outreach_brief: 2-3 sentences a marketer could paste into a DM to open a collab conversation, referencing what this account genuinely cares about. No hype words."""
    msg = client.messages.create(model=model, max_tokens=800,
                                 messages=[{"role": "user", "content": prompt}])
    text = msg.content[0].text.strip()
    text = re.sub(r"^```(json)?|```$", "", text, flags=re.M).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"verticals": scores["verticals"], "summary": text[:600], "red_flags": [], "outreach_brief": ""}
