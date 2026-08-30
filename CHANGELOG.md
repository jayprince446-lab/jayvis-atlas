# Jayvis Atlas — Patch Pack v1.1.0

Reconstructed from your build log, patched, and verified. **Test suite: 29/29 passing** (was 8/8 with weak assertions). Frontend is included unchanged — all fixes are backend-only.

## How to apply

Drop-in replacement: back up your current `backend/` folder, then copy this `backend/` over it. Regenerate seed data if you want the new provenance labels:

```bash
cd backend && source .venv/bin/activate
python3 app/data/seed_generator.py
PYTHONPATH=. pytest tests/test_api.py -v
```

## Fixes by file

### `app/services/ai_analyst.py` (rewritten)
- **Routing**: replaced first-match keyword chain with weighted score-based routing. Generic modifiers ("impact", "affect") no longer hijack queries to the weather tool. Tie-breaks favor the most specific domain (property > traffic > contracts > weather). Verified against the misroute table from the review — all previously misrouted queries now hit the right tool.
- **Radius regex**: `(\d+)\s*[- ]?\s*(?:miles?|mi)\b` — now parses "40-mile radius" and "40mi" instead of silently falling back to the default.
- **Property lookup**: no longer defaults to Brickell when nothing matches. Token matching strips punctuation and ignores street suffixes; no confident match → honest "no matching property" response listing indexed parcels.
- **Weather tool**: "Recommended Immediate Actions" are now generated from the *actual impacted jobs* (crew names, risk levels) instead of hardcoded strings. Storm proximity (mi + in-cone flag) shown per job.
- **Contracts tool**: empty result sets now say so honestly; "Strategic Bidding Insights" are derived only from contracts actually in the result set.

### `app/services/data_service.py` (rewritten)
- **`evaluate_watchzone` now implements all four trigger branches**: solicitations (with `category_filters` honored), weather hazards (polygon intersection both directions), road closures, and permit activity. Previously three of the four UI toggles were dead switches.
- **Polygon watch zones are honored** via `_point_in_zone()` — no more silent fallback to center+radius.
- **Persistence**: `add_watchzone` and `dismiss_alert` now write `watchzones.json` back to disk. Zones and dismissals survive restarts.
- **Alert IDs** are UUID-based (`alt-auto-<8 hex>`) — no collision risk.
- **Idempotent evaluation**: re-evaluating a zone never creates duplicate alerts (entity+zone dedupe).

### `app/main.py`
- **POST /api/watchzones now validates against the `WatchZone` Pydantic schema** — malformed payloads get 422 instead of polluting the store. Returns 201.
- **`response_model` on all GET endpoints** — the schemas you defined are now actually enforced on the way out.
- **CORS fixed**: explicit dev origins, `allow_credentials=False` (wildcard+credentials is spec-invalid and browsers reject it). Vite proxy still handles dev traffic.
- `radius_miles` query param validated (`gt=0, le=500`).

### `app/models/schemas.py`
- Added `distance_miles: Optional[float]` to `ContractOpportunity` so radius-search responses pass response-model validation without stripping the field (your frontend type already expected it).

### `app/services/geospatial_service.py`
- `calculate_storm_intersection` docstring now matches behavior; added `distance_to_track_miles()` — the seeded `track_points` forecast data is finally used in the math (45-mile track proximity threshold).

### `app/services/report_generator.py`
- Removed `\$` invalid escape sequences (SyntaxWarning on Python 3.12+ — the v2 rewrite missed this file).
- Section 3's site-specific claims ("170+ mph debris zone", "direct arterial access") are now explicitly labeled as **regional general guidance** pending site verification — no more fabricated specifics in a document with an "audit verification" section.

### `app/data/seed_generator.py`
- **Portability**: `data_dir` derived from `__file__` (was a hardcoded absolute path to your machine).
- **Dynamic timestamps** via `datetime.now(timezone.utc)` (was frozen at 2026-08-30).
- **Provenance honesty**: synthetic agency-sourced records now labeled `data_mode: "MODELED"` via a `DEMO_DATA_MODE` constant instead of claiming "LIVE" with 0.99 confidence.

### `tests/test_api.py` (8 → 29 tests)
- Analyst tests now assert **match counts and tool identity**, not just template headers (the old tests passed even when the "repair" trade-filter bug zeroed all results).
- New: parametrized **routing regression table** (6 queries), hyphenated radius parse, honest property no-match, watchzone full-evaluation (all 4 trigger categories must fire) + **persistence to disk** + idempotency, 422 schema rejection, alert-dismiss persistence, geo math unit tests (haversine vs known distance, polygon, radius, track distance), and 404 coverage.

## Known remaining items (not patched — frontend scope)
- App.tsx state orchestration (13 `useState` stores) → TanStack Query + Zustand when you add the next feature.
- README overclaims: "3D vector map with 3D buildings" (raster basemap, pitch only) and "Agentic AI" (rule-based engine — which is the *safe* design; if you add a real LLM later, keep this engine as the tool layer).
- Global `user-select: none` will frustrate users copying report text.
