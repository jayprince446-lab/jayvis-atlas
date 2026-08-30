"""Canonical Atlas event schema (event/v1).

Bitemporal by design: occurred_at (when the thing happened in the world) is
distinct from ingested_at (when Atlas learned about it). Both are REQUIRED —
this is the foundation of every temporal claim the system makes.
"""
import os
import time
import uuid
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.models.schemas import EvidenceCitation

EVENT_SCHEMA_VERSION = "event/v1"

EDGE_TYPES = ("caused_by", "correlated_with", "supersedes", "contradicts")

_last_ms = 0
_seq = 0

def uuid7() -> str:
    """RFC 9562 UUIDv7 — time-ordered, lexicographically sortable event IDs.
    Process-monotonic: the sequence counter fills rand_a and rand_b (not random
    bits) so IDs remain strictly ordered even within the same millisecond."""
    global _last_ms, _seq
    ms = int(time.time() * 1000) & 0xFFFFFFFFFFFF
    if ms > _last_ms:
        _last_ms, _seq = ms, 0
    else:
        _seq += 1
        ms = _last_ms
    value = (ms << 80) | (0x7 << 76) | (((_seq >> 50) & 0xFFF) << 64) | (0b10 << 62) | (_seq & 0x3FFFFFFFFFFFFFFF)
    return str(uuid.UUID(int=value))

class EventEdge(BaseModel):
    edge_type: str = Field(..., description="caused_by | correlated_with | supersedes | contradicts")
    target_event_id: str

class AtlasEvent(BaseModel):
    event_id: str = Field(default_factory=uuid7)
    schema_version: str = EVENT_SCHEMA_VERSION
    event_type: str  # e.g. "dataset.loaded", "alert.generated", "decision.scored", "action.approved", "outcome.recorded"
    occurred_at: str   # world-time (ISO 8601)
    ingested_at: str   # system-time (ISO 8601)
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    actor: str = "atlas"  # atlas | prime | user:<id> | system component
    entity_refs: List[Dict[str, str]] = []  # [{"entity_type": "contract", "entity_id": "cnt-001"}]
    edges: List[EventEdge] = []
    payload: Dict[str, Any] = {}
    source: Optional[EvidenceCitation] = None  # provenance — extends v1.1 EvidenceCitation
    confidence: float = Field(1.0, ge=0.0, le=1.0)
