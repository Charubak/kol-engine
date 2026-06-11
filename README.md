# KOL Engine - X Influencer Intelligence & ROI for Web3

Vet X (Twitter) KOLs across **every Web3 vertical** - perps, spot DEXs, lending & borrowing, RWA, stablecoins, prediction markets, yield & restaking, L1/L2 infra, AI x crypto, wallets, gaming/NFT, security, macro research, and general crypto - then close the loop with **ref-link attribution** so every placement reports clicks, signups, activations, and real CAC per influencer.

Built by [Charubak Chakrabarti](https://web3growthlab.com). Live demo page: https://web3growthlab.com/kol-engine/

## Why

KOLs are the most expensive, least measured channel in crypto. Teams pick them by follower count, pay, and never find out what worked. This engine answers two questions:

1. **Before you pay:** is this account real - engagement authenticity, niche fit, shill density?
2. **After you pay:** what did each KOL actually produce - CAC per signup, CAC per activated user?

## Quick start

```bash
git clone https://github.com/Charubak/kol-engine && cd kol-engine
pip install -r requirements.txt
cp .env.example .env          # add keys (all optional, see below)
python scripts/seed_demo.py   # optional: synthetic demo data
uvicorn main:app --port 8400  # open http://localhost:8400
```

The dashboard at `http://localhost:8400` runs live against your database. The same front-end is published on web3growthlab.com in demo mode (synthetic data) and can connect to your local backend from the browser.

## Data sources (pick what fits your budget)

| Source | Cost (2026) | Setup |
|---|---|---|
| Official X API, pay-per-use | ~$0.005/post read → ~$1 per 200-post vet | `X_BEARER_TOKEN` |
| twitterapi.io | ~5-10x cheaper for bulk | `TWITTERAPI_IO_KEY` |
| CSV import | free | `python scripts/import_csv.py posts.csv perps,lending-borrowing` |

The **attribution half needs no X API at all**: ref links + your own analytics.

`ANTHROPIC_API_KEY` (optional) turns on the Claude analysis chain: refined vertical classification, plain-English vetting summaries, red flags, and outreach briefs. Without it the engine still works on heuristics.

## Scoring model

- **Engagement authenticity (0-100):** engagement per view, reply-to-like ratio (real conversation), volatility (spiky = bought reach on flagship posts).
- **Niche fit (0-100):** keyword + Claude classification against the campaign's target verticals.
- **Shill density (0-100, lower better):** share of promo/paid-pattern posts in the sample.
- **Composite:** 45% authenticity + 30% niche fit + 25% inverse shill density.

## Attribution flow

```
create campaign -> add placement (KOL, cost) -> get ref link  /r/<code>
KOL posts the link -> click logged -> redirect to DESTINATION_URL
your signup flow calls POST /api/events {ref_code, kind: "signup"|"activation"}
dashboard ROI tab ranks every KOL by CAC
```

## API

- `GET  /api/kols?vertical=lending-borrowing` - ranked KOLs
- `POST /api/vet {handle, target_verticals}` - pull posts, score, store
- `POST /api/campaigns`, `POST /api/campaigns/{id}/placements` - returns ref code
- `GET  /api/roi` - CAC per placement
- `POST /api/events {ref_code, kind}` - signup/activation webhook
- `GET  /r/{code}` - tracked redirect

## Notes

- Demo dataset (`scripts/seed_demo.py`) is fully synthetic - fictional handles, fictional numbers.
- Respect X's terms and applicable disclosure rules when running paid KOL campaigns.

MIT License.
