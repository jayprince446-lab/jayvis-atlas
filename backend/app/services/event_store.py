"""Immutable event store: append-only JSONL with SHA-256 hash chaining.

Each record stores prev_hash + its own content hash. verify() walks the chain
and reports the FIRST divergent link. Tampering with record N is detected at N.
"""
import hashlib
import json
import os
import threading
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
from app.models.events import AtlasEvent, EventEdge

EVENTS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "events.jsonl")
GENESIS_HASH = "0" * 64

def _canonical(record: Dict[str, Any]) -> bytes:
    return json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")

def _content_hash(record: Dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256(_canonical(body)).hexdigest()

class EventStore:
    def __init__(self, path: str = EVENTS_PATH):
        self.path = path
        self._lock = threading.Lock()
        self._events: List[Dict[str, Any]] = []
        self._load()

    def _load(self):
        self._events = []
        if os.path.exists(self.path):
            with open(self.path, "r") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self._events.append(json.loads(line))

    def append(self, event: AtlasEvent) -> Dict[str, Any]:
        with self._lock:
            prev_hash = self._events[-1]["hash"] if self._events else GENESIS_HASH
            record = event.model_dump()
            record["prev_hash"] = prev_hash
            record["hash"] = _content_hash(record)
            self._events.append(record)
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "a") as f:
                f.write(json.dumps(record) + "\n")
            return record

    def emit(self, event_type: str, payload: Dict[str, Any],
             occurred_at: Optional[str] = None,
             entity_refs: Optional[List[Dict[str, str]]] = None,
             edges: Optional[List[Dict[str, str]]] = None,
             source: Optional[Dict[str, Any]] = None,
             confidence: float = 1.0,
             actor: str = "atlas",
             valid_from: Optional[str] = None,
             valid_until: Optional[str] = None) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        ev = AtlasEvent(
            event_type=event_type,
            occurred_at=occurred_at or now,
            ingested_at=now,
            valid_from=valid_from,
            valid_until=valid_until,
            actor=actor,
            entity_refs=entity_refs or [],
            edges=[EventEdge(**e) for e in (edges or [])],
            payload=payload,
            source=source,
            confidence=confidence,
        )
        return self.append(ev)

    def verify(self) -> Tuple[bool, str]:
        """Walk the chain. Returns (ok, detail). Reports first divergent link."""
        prev = GENESIS_HASH
        for i, rec in enumerate(self._events):
            if rec.get("prev_hash") != prev:
                return False, f"chain break at record {i} ({rec.get('event_id')}): prev_hash mismatch"
            if rec.get("hash") != _content_hash(rec):
                return False, f"content tamper at record {i} ({rec.get('event_id')}): hash mismatch"
            prev = rec["hash"]
        return True, f"chain intact: {len(self._events)} records verified"

    def query(self, event_type: Optional[str] = None,
              entity_id: Optional[str] = None,
              since: Optional[str] = None,
              until: Optional[str] = None) -> List[Dict[str, Any]]:
        results = []
        for rec in self._events:
            if event_type and rec.get("event_type") != event_type:
                continue
            if entity_id and not any(r.get("entity_id") == entity_id for r in rec.get("entity_refs", [])):
                continue
            if since and rec.get("occurred_at", "") < since:
                continue
            if until and rec.get("occurred_at", "") > until:
                continue
            results.append(rec)
        return results

    def edges_from(self, event_id: str) -> List[Dict[str, Any]]:
        for rec in self._events:
            if rec.get("event_id") == event_id:
                return rec.get("edges", [])
        return []

    def edges_to(self, event_id: str) -> List[Dict[str, Any]]:
        """Reverse traversal: events pointing AT this event."""
        return [
            {"event_id": r["event_id"], "event_type": r["event_type"], "edge_type": e["edge_type"]}
            for r in self._events
            for e in r.get("edges", [])
            if e.get("target_event_id") == event_id
        ]

    def __len__(self):
        return len(self._events)

event_store = EventStore()
