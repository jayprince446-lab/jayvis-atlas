"""Evidence & provenance service.

Confidence propagation rules (documented, enforced, tested):
  - DERIVATION (a record derived from sources): confidence = min(inputs).
    A derivation is only as strong as its weakest input.
  - CORROBORATION (independent sources agreeing): noisy-OR:
    1 - prod(1 - c_i). Independent agreement raises confidence.
A derived event can NEVER exceed its weakest input's confidence.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.models.schemas import EvidenceCitation

def derive_confidence(inputs: List[Dict[str, Any]], transform_confidence: float = 1.0) -> float:
    """min-rule for derivations. transform_confidence models pipeline reliability."""
    if not inputs:
        return 0.0
    weakest = min(i.get("confidence_score", i.get("confidence", 0.0)) for i in inputs)
    return round(min(weakest, transform_confidence), 4)

def corroborate_confidence(sources: List[Dict[str, Any]]) -> float:
    """Noisy-OR for independent corroboration."""
    if not sources:
        return 0.0
    product = 1.0
    for s in sources:
        product *= (1.0 - s.get("confidence_score", s.get("confidence", 0.0)))
    return round(1.0 - product, 4)

def make_provenance(source_name: str, source_agency: str,
                    confidence: float, data_mode: str,
                    source_url: Optional[str] = None,
                    freshness_seconds: int = 60) -> Dict[str, Any]:
    ev = EvidenceCitation(
        source_name=source_name,
        source_agency=source_agency,
        source_url=source_url,
        retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
        confidence_score=max(0.0, min(1.0, confidence)),
        data_mode=data_mode,
        freshness_seconds=freshness_seconds,
    )
    return ev.model_dump()
