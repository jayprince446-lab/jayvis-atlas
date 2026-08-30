"""Opportunity scoring — deterministic weighted model (v1.2).

score = urgency*w_u + impact*w_i + feasibility*w_f   (0-100)
Every response includes per-feature contributions that sum EXACTLY to the score.
Labeled MODELED until calibration against real outcome events exists.
"""
import math
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from app.services.data_service import data_service
from app.services.geospatial_service import haversine_distance_miles

SCORING_CONFIG_VERSION = "scoring/v1"

# versioned weights — changing these changes scores; bump the version
WEIGHTS = {"urgency": 0.35, "impact": 0.40, "feasibility": 0.25}

HQ_COORD = [-80.3015, 26.0078]  # Pembroke Pines base of operations
ALIGNED_TRADES = ["roofing", "hvac", "mechanical", "civil", "electrical"]

def _urgency(deadline_iso: str) -> float:
    try:
        dl = datetime.fromisoformat(deadline_iso.replace("Z", "+00:00"))
        days = (dl - datetime.now(timezone.utc)).total_seconds() / 86400.0
    except Exception:
        return 50.0
    if days <= 0: return 0.0          # expired = not actionable
    if days <= 7: return 100.0
    if days >= 90: return 10.0
    return round(100.0 - (days - 7) * (90.0 / 83.0), 2)

def _impact(value: float, set_aside: Optional[str]) -> float:
    # log scale: $50k -> ~30, $1M -> ~70, $5M -> ~90
    base = max(0.0, min(100.0, 30.0 + 20.0 * math.log10(max(value, 1.0) / 50000.0)))
    if set_aside and set_aside not in ("None", ""):
        base += 10.0  # set-asides improve win probability for qualified bidders
    return round(min(base, 100.0), 2)

def _feasibility(coord: Optional[List[float]], category: str, hq: List[float]) -> float:
    score = 100.0
    if coord:
        dist = haversine_distance_miles(coord, hq)
        score -= min(60.0, dist * 1.2)   # each mile costs 1.2, capped at -60
    if not any(t in (category or "").lower() for t in ALIGNED_TRADES):
        score -= 25.0                     # outside core trades
    return round(max(0.0, score), 2)

def score_opportunity(contract: Dict[str, Any], hq: Optional[List[float]] = None) -> Dict[str, Any]:
    hq = hq or HQ_COORD
    u = _urgency(contract.get("deadline", ""))
    i = _impact(contract.get("estimated_value", 0), contract.get("set_aside"))
    f = _feasibility(contract.get("coordinates"), contract.get("category", ""), hq)

    contributions = {
        "urgency": round(u * WEIGHTS["urgency"], 4),
        "impact": round(i * WEIGHTS["impact"], 4),
        "feasibility": round(f * WEIGHTS["feasibility"], 4),
    }
    total = round(sum(contributions.values()), 2)
    # exact-sum invariant: reconcile rounding into the largest contribution
    drift = round(total - sum(contributions.values()), 4)
    if drift != 0:
        biggest = max(contributions, key=contributions.get)
        contributions[biggest] = round(contributions[biggest] + drift, 4)

    return {
        "contract_id": contract.get("id"),
        "score": total,
        "grade": "A" if total >= 75 else "B" if total >= 55 else "C" if total >= 35 else "D",
        "components": {"urgency": u, "impact": i, "feasibility": f},
        "feature_contributions": contributions,
        "weights": WEIGHTS,
        "config_version": SCORING_CONFIG_VERSION,
        "data_mode": "MODELED",
        "calibrated": False,
        "calibration_note": "Uncalibrated heuristic. Calibration begins after >=30 outcome events.",
    }

def rank_opportunities(hq: Optional[List[float]] = None) -> List[Dict[str, Any]]:
    scored = [score_opportunity(c, hq) for c in data_service.get_contracts()]
    scored.sort(key=lambda s: s["score"], reverse=True)
    for rank, s in enumerate(scored, start=1):
        s["rank"] = rank
    return scored
