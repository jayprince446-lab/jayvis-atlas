"""Jayvis Prime tool interface (Phase 1: in-process adapters with manifests).

Pipeline per execution: discover -> validate -> execute (timeout enforced) -> verify.
Permissions: read | derive | actuate.  actuate requires a Prime approval token.
Approval requests/grants are EVENTS in the fabric — the audit trail of who
approved what, when, lives in the event store, not in the adapter.
"""
import jsonschema
import threading
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from app.services.event_store import event_store
from app.services.evidence_service import derive_confidence

# ── Tool manifests: JSON Schema I/O + capability/permission metadata ──
TOOL_MANIFESTS: Dict[str, Dict[str, Any]] = {
    "atlas.procurement_search": {
        "version": "1.0", "permissions": ["read"], "cost_class": "low",
        "timeout_ms": 5000, "retry_policy": {"max_retries": 2, "backoff": "exponential"},
        "description": "Geospatial radius search over public solicitations.",
        "input_schema": {
            "type": "object",
            "properties": {
                "lat": {"type": "number"}, "lon": {"type": "number"},
                "radius_miles": {"type": "number", "default": 25},
                "category": {"type": ["string", "null"]},
            },
            "required": ["lat", "lon"],
        },
        "output_schema": {
            "type": "object",
            "properties": {"matches": {"type": "array"}, "count": {"type": "integer"}},
            "required": ["matches", "count"],
        },
    },
    "atlas.weather_impact": {
        "version": "1.0", "permissions": ["read", "derive"], "cost_class": "low",
        "timeout_ms": 5000, "retry_policy": {"max_retries": 2, "backoff": "exponential"},
        "description": "Storm/flood intersection analysis against active job sites.",
        "input_schema": {"type": "object", "properties": {}},
        "output_schema": {
            "type": "object",
            "properties": {"impacted": {"type": "array"}, "count": {"type": "integer"}},
            "required": ["impacted", "count"],
        },
    },
    "atlas.score_opportunities": {
        "version": "1.0", "permissions": ["read", "derive"], "cost_class": "low",
        "timeout_ms": 5000, "retry_policy": {"max_retries": 1, "backoff": "exponential"},
        "description": "Deterministic opportunity scoring (urgency x impact x feasibility), MODELED.",
        "input_schema": {"type": "object", "properties": {"hq": {"type": ["array", "null"]}}},
        "output_schema": {
            "type": "object",
            "properties": {"ranked": {"type": "array"}, "count": {"type": "integer"}},
            "required": ["ranked", "count"],
        },
    },
    "atlas.emit_alert": {
        "version": "1.0", "permissions": ["actuate"], "cost_class": "medium",
        "timeout_ms": 3000, "retry_policy": {"max_retries": 0},
        "description": "Emit an operations alert. ACTUATE-class: requires approval token.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"}, "severity": {"type": "string"},
                "details": {"type": "string"}, "coordinates": {"type": "array"},
            },
            "required": ["title", "severity", "details"],
        },
        "output_schema": {
            "type": "object",
            "properties": {"alert_id": {"type": "string"}},
            "required": ["alert_id"],
        },
    },
}

class PrimeApprovalRequired(Exception):
    def __init__(self, approval_id: str):
        self.approval_id = approval_id
        super().__init__(f"actuate-class tool requires approval; request id {approval_id}")

class PrimeAdapter:
    def __init__(self):
        self._approvals: Dict[str, Dict[str, Any]] = {}
        self._tokens: Dict[str, str] = {}  # token -> approval_id

    # DISCOVER
    def catalog(self) -> List[Dict[str, Any]]:
        return [{"name": name, **{k: v for k, v in m.items() if k in
                ("version", "permissions", "cost_class", "timeout_ms", "retry_policy", "description",
                 "input_schema", "output_schema")}}
                for name, m in TOOL_MANIFESTS.items()]

    def manifest(self, tool: str) -> Optional[Dict[str, Any]]:
        m = TOOL_MANIFESTS.get(tool)
        return {"name": tool, **m} if m else None

    # APPROVAL GATE (approval lifecycle recorded as events in the fabric)
    def request_approval(self, tool: str, input_data: Dict[str, Any], requested_by: str = "prime") -> Dict[str, Any]:
        import uuid as _uuid
        approval_id = f"apv-{_uuid.uuid4().hex[:10]}"
        self._approvals[approval_id] = {
            "approval_id": approval_id, "tool": tool, "input": input_data,
            "requested_by": requested_by, "status": "pending",
            "requested_at": datetime.now(timezone.utc).isoformat(),
        }
        event_store.emit(
            "approval.requested",
            payload={"approval_id": approval_id, "tool": tool, "input": input_data},
            actor=requested_by,
        )
        return self._approvals[approval_id]

    def grant_approval(self, approval_id: str, approved_by: str = "prime") -> Dict[str, Any]:
        apv = self._approvals.get(approval_id)
        if not apv or apv["status"] != "pending":
            return {"error": "unknown or non-pending approval"}
        import uuid as _uuid
        token = f"tok-{_uuid.uuid4().hex[:16]}"
        apv["status"] = "approved"
        apv["approved_by"] = approved_by
        apv["approved_at"] = datetime.now(timezone.utc).isoformat()
        self._tokens[token] = approval_id
        event_store.emit(
            "approval.granted",
            payload={"approval_id": approval_id, "tool": apv["tool"], "approved_by": approved_by},
            actor=approved_by,
            edges=[{"edge_type": "caused_by", "target_event_id":
                    self._find_event("approval.requested", approval_id) or ""}],
        )
        return {"approval_id": approval_id, "token": token}

    def _find_event(self, event_type: str, approval_id: str) -> Optional[str]:
        for e in event_store.query(event_type=event_type):
            if e.get("payload", {}).get("approval_id") == approval_id:
                return e["event_id"]
        return None

    # EXECUTE: validate -> run (timeout) -> verify
    def execute(self, tool: str, input_data: Dict[str, Any],
                approval_token: Optional[str] = None, actor: str = "prime") -> Dict[str, Any]:
        manifest = TOOL_MANIFESTS.get(tool)
        if not manifest:
            return {"error": f"unknown tool: {tool}", "stage": "discover"}

        # approval gate for actuate-class
        if "actuate" in manifest["permissions"]:
            apv_id = self._tokens.get(approval_token or "")
            if not apv_id:
                req = self.request_approval(tool, input_data, requested_by=actor)
                return {"error": "approval_required", "approval_id": req["approval_id"],
                        "stage": "approval_gate"}

        # VALIDATE input against manifest schema
        try:
            jsonschema.validate(input_data, manifest["input_schema"])
        except jsonschema.ValidationError as e:
            return {"error": f"input validation failed: {e.message}", "stage": "validate"}

        # EXECUTE with enforced timeout
        timeout_s = manifest["timeout_ms"] / 1000.0
        result_box: Dict[str, Any] = {}
        def _run():
            result_box["output"] = self._dispatch(tool, input_data)
        t = threading.Thread(target=_run, daemon=True)
        t.start()
        t.join(timeout=timeout_s)
        if t.is_alive():
            event_store.emit("tool.timeout", payload={"tool": tool}, actor="atlas")
            return {"error": f"tool exceeded timeout ({manifest['timeout_ms']}ms)", "stage": "execute"}
        if "error" in result_box.get("output", {}):
            return {**result_box["output"], "stage": "execute"}

        output = result_box.get("output", {})

        # VERIFY output against manifest schema
        try:
            jsonschema.validate(output, manifest["output_schema"])
        except jsonschema.ValidationError as e:
            event_store.emit("tool.verify_failed", payload={"tool": tool, "reason": e.message}, actor="atlas")
            return {"error": f"output verification failed: {e.message}", "stage": "verify"}

        # success: audit event with provenance-chained confidence
        conf = derive_confidence(
            [s for s in output.get("_sources", [])], transform_confidence=0.98
        ) if output.get("_sources") else 0.98
        output.pop("_sources", None)
        event_store.emit(
            "tool.executed",
            payload={"tool": tool, "actor": actor},
            confidence=conf,
            actor=actor,
        )
        return {"status": "ok", "tool": tool, "output": output, "confidence": conf}

    def _dispatch(self, tool: str, inp: Dict[str, Any]) -> Dict[str, Any]:
        from app.services.data_service import data_service
        from app.services.geospatial_service import calculate_storm_intersection
        from app.services.scoring_service import rank_opportunities
        if tool == "atlas.procurement_search":
            matches = data_service.search_contracts_nearby(
                [inp["lon"], inp["lat"]], inp.get("radius_miles", 25), category=inp.get("category"))
            return {"matches": matches, "count": len(matches),
                    "_sources": [m.get("evidence", {}) for m in matches[:4]]}
        if tool == "atlas.weather_impact":
            impacted = calculate_storm_intersection(
                data_service.get_jobs(), data_service.get_weather_hazards())
            return {"impacted": impacted, "count": len(impacted),
                    "_sources": [w.get("evidence", {}) for w in data_service.get_weather_hazards()]}
        if tool == "atlas.score_opportunities":
            ranked = rank_opportunities(inp.get("hq"))
            return {"ranked": ranked, "count": len(ranked)}
        if tool == "atlas.emit_alert":
            import uuid as _uuid
            alert_id = f"alt-prime-{_uuid.uuid4().hex[:8]}"
            data_service.alerts.insert(0, {
                "id": alert_id, "watch_zone_id": "prime", "watch_zone_name": "Jayvis Prime",
                "title": inp["title"], "category": "Operations", "severity": inp["severity"],
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "coordinates": inp.get("coordinates", [-80.2, 26.0]),
                "details": inp["details"], "entity_id": None, "entity_type": None, "dismissed": False,
            })
            data_service._save_watchzones()
            return {"alert_id": alert_id}
        return {"error": f"no dispatch for {tool}"}

prime_adapter = PrimeAdapter()
