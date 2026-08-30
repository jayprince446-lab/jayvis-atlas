"""Ed25519-signed tool packages (.atp) — the Phase 2 trust gate (v1.3-alpha).

A .atp package is a gzipped tar archive containing:

  manifest.json   tool manifest in the same JSON-Schema shape as
                  prime_adapter.TOOL_MANIFESTS entries, plus a required
                  "name" and an optional "signer_key_id"
  signature.sig   base64 Ed25519 signature over
                  sha256(manifest.json bytes + all code/ file bytes in
                  sorted-path order)  [the raw 32-byte digest is signed]
  code/           package payload files

Trust store (backend/app/data/trusted_keys.json):
  {"keys": {key_id: base64_raw_ed25519_pubkey}, "revoked": [key_id, ...]}

Revocation is enforced at install time AND re-checked on every catalog
listing (installed_catalog() withholds packages whose signer is revoked or
no longer trusted).

Hot execution of package code is OUT OF SCOPE for v1.3-alpha — that is what
Phase 3/WASM is for. Install = verify + register + catalog listing only.

Only the dev PUBLIC key lives in trusted_keys.json. No private key is ever
committed; tests generate ephemeral keypairs (see tests/test_v13.py).
"""
import base64
import binascii
import hashlib
import io
import json
import os
import tarfile
import threading
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple

import jsonschema
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from app.services.event_store import event_store

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
TRUSTED_KEYS_PATH = os.path.join(DATA_DIR, "trusted_keys.json")
PACKAGES_PATH = os.path.join(DATA_DIR, "packages.json")

MAX_PACKAGE_BYTES = 20 * 1024 * 1024   # compressed blob cap (tar-bomb guard)
MAX_PACKAGE_MEMBERS = 512
MAX_MEMBER_BYTES = 20 * 1024 * 1024    # per-member uncompressed cap

# Manifest shape mirrors prime_adapter.TOOL_MANIFESTS entries, plus "name"
# (the dict key there) and optional "signer_key_id".
MANIFEST_SCHEMA = {
    "type": "object",
    "required": ["name", "version", "permissions", "timeout_ms",
                 "input_schema", "output_schema"],
    "properties": {
        "name": {"type": "string", "pattern": "^[a-zA-Z0-9_.-]+$"},
        "version": {"type": "string"},
        "permissions": {
            "type": "array", "minItems": 1,
            "items": {"type": "string", "enum": ["read", "derive", "actuate"]},
        },
        "cost_class": {"type": "string"},
        "timeout_ms": {"type": "integer", "minimum": 1},
        "retry_policy": {"type": "object"},
        "description": {"type": "string"},
        "input_schema": {"type": "object"},
        "output_schema": {"type": "object"},
        "signer_key_id": {"type": "string"},
    },
    "additionalProperties": True,
}


def _reject(reason: str, package_hash: Optional[str] = None,
            signer_key_id: Optional[str] = None) -> Dict[str, Any]:
    return {"ok": False, "reason": reason, "package_hash": package_hash,
            "signer_key_id": signer_key_id, "manifest": None}


def package_digest(manifest_bytes: bytes, code_files: List[Tuple[str, bytes]]) -> bytes:
    """sha256(manifest.json bytes + all code/ file bytes in sorted-path order)."""
    h = hashlib.sha256()
    h.update(manifest_bytes)
    for _path, data in sorted(code_files, key=lambda item: item[0]):
        h.update(data)
    return h.digest()


# ── trust store ──

class TrustStore:
    """File-backed trusted/revoked Ed25519 key store.

    The file is re-read on every lookup so revocation edits take effect
    without a restart (this is what makes re-checking on catalog listing
    meaningful).
    """

    def __init__(self, path: str = TRUSTED_KEYS_PATH):
        self.path = path

    def _load(self) -> Dict[str, Any]:
        try:
            with open(self.path) as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            return {"keys": {}, "revoked": []}
        if not isinstance(data, dict):
            return {"keys": {}, "revoked": []}
        data.setdefault("keys", {})
        data.setdefault("revoked", [])
        return data

    def public_key_bytes(self, key_id: str) -> Optional[bytes]:
        b64 = self._load()["keys"].get(key_id)
        if not b64:
            return None
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError):
            return None
        return raw if len(raw) == 32 else None

    def is_revoked(self, key_id: str) -> bool:
        return key_id in self._load()["revoked"]


# ── installed package registry ──

class PackageRegistry:
    """Registry of verified, installed packages.

    In-memory + persisted to a JSON file (one record per package, deduped by
    package_hash). Registration/catalog only — execution is Phase 3/WASM.
    """

    def __init__(self, path: str = PACKAGES_PATH):
        self.path = path
        self._lock = threading.Lock()
        self._records: List[Dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path) as f:
                records = json.load(f)
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(records, list):
            return
        seen = set()
        for rec in records:
            h = rec.get("package_hash") if isinstance(rec, dict) else None
            if h and h not in seen:
                seen.add(h)
                self._records.append(rec)

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self._records, f, indent=2)
        os.replace(tmp, self.path)

    def register(self, manifest: Dict[str, Any], package_hash: str,
                 signer_key_id: str) -> Dict[str, Any]:
        with self._lock:
            for rec in self._records:
                if rec["package_hash"] == package_hash:
                    return rec  # idempotent reinstall of identical bytes
            rec = {
                "tool_name": manifest["name"],
                "version": manifest.get("version"),
                "manifest": manifest,
                "package_hash": package_hash,
                "signer_key_id": signer_key_id,
                "installed_at": datetime.now(timezone.utc).isoformat(),
            }
            self._records.append(rec)
            self._save()
            return rec

    def unregister(self, package_hash: str) -> bool:
        with self._lock:
            before = len(self._records)
            self._records = [r for r in self._records if r.get("package_hash") != package_hash]
            if len(self._records) != before:
                self._save()
                return True
            return False

    def records(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._records)

    def catalog_entries(self, store: TrustStore) -> List[Dict[str, Any]]:
        """Manifests in prime_adapter.catalog() shape.

        Trust is RE-CHECKED on every listing: packages whose signer key has
        been revoked or removed from the trust store are withheld.
        """
        entries = []
        for rec in self.records():
            kid = rec.get("signer_key_id")
            if not kid or store.is_revoked(kid) or store.public_key_bytes(kid) is None:
                continue
            m = rec.get("manifest", {})
            entry = {"name": rec["tool_name"]}
            for k in ("version", "permissions", "cost_class", "timeout_ms",
                      "retry_policy", "description", "input_schema", "output_schema"):
                if k in m:
                    entry[k] = m[k]
            entries.append(entry)
        return entries


# ── verification ──

def _read_member(tf: tarfile.TarFile, name: str) -> bytes:
    f = tf.extractfile(name)
    if f is None:
        raise KeyError(name)
    data = f.read(MAX_MEMBER_BYTES + 1)
    if len(data) > MAX_MEMBER_BYTES:
        raise ValueError(f"member {name} exceeds size limit")
    return data


def verify_package(blob: bytes, key_id: Optional[str] = None,
                   store: Optional[TrustStore] = None) -> Dict[str, Any]:
    """Verify a .atp blob against the trust store.

    Returns {ok, reason, package_hash, signer_key_id, manifest}. Rejects:
    not-a-tar, missing manifest/signature, malformed manifest, bad signature
    (content hash mismatch), unknown key, revoked key.
    """
    store = store if store is not None else trust_store

    if not isinstance(blob, (bytes, bytearray)) or not blob:
        return _reject("empty package blob")
    if len(blob) > MAX_PACKAGE_BYTES:
        return _reject(f"package exceeds {MAX_PACKAGE_BYTES}-byte limit")

    try:
        tf = tarfile.open(fileobj=io.BytesIO(bytes(blob)), mode="r:*")
    except (tarfile.TarError, EOFError, OSError, ValueError):
        return _reject("not a tar archive (.atp must be a tar.gz)")

    with tf:
        try:
            members = {m.name: m for m in tf.getmembers() if m.isfile()}
        except (tarfile.TarError, EOFError):
            return _reject("not a tar archive (.atp must be a tar.gz)")
        if len(members) > MAX_PACKAGE_MEMBERS:
            return _reject(f"package has too many members (>{MAX_PACKAGE_MEMBERS})")

        if "manifest.json" not in members:
            return _reject("missing manifest.json")
        if "signature.sig" not in members:
            return _reject("missing signature.sig (package is unsigned)")

        try:
            manifest_bytes = _read_member(tf, "manifest.json")
            sig_bytes = _read_member(tf, "signature.sig")
            code_files = [
                (name, _read_member(tf, name))
                for name in members if name.startswith("code/")
            ]
        except (KeyError, ValueError, tarfile.TarError, EOFError) as e:
            return _reject(f"unreadable package member: {e}")

    try:
        manifest = json.loads(manifest_bytes)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _reject("malformed manifest: manifest.json is not valid JSON")
    if not isinstance(manifest, dict):
        return _reject("malformed manifest: manifest.json must be a JSON object")
    try:
        jsonschema.validate(manifest, MANIFEST_SCHEMA)
    except jsonschema.ValidationError as e:
        return _reject(f"malformed manifest: {e.message}")

    try:
        signature = base64.b64decode(sig_bytes.strip(), validate=True)
    except (binascii.Error, ValueError):
        return _reject("malformed signature.sig (not base64)")

    digest = package_digest(manifest_bytes, code_files)
    package_hash = digest.hex()

    signer = key_id or manifest.get("signer_key_id")
    if not signer:
        return _reject("no signer key id (pass request key_id or set manifest "
                       "signer_key_id)", package_hash=package_hash)

    pub_bytes = store.public_key_bytes(signer)
    if pub_bytes is None:
        return _reject(f"unknown signer key: {signer}",
                       package_hash=package_hash, signer_key_id=signer)
    if store.is_revoked(signer):
        return _reject(f"revoked signer key: {signer}",
                       package_hash=package_hash, signer_key_id=signer)

    try:
        Ed25519PublicKey.from_public_bytes(pub_bytes).verify(signature, digest)
    except InvalidSignature:
        return _reject("bad signature (content hash mismatch)",
                       package_hash=package_hash, signer_key_id=signer)

    return {"ok": True, "reason": None, "package_hash": package_hash,
            "signer_key_id": signer, "manifest": manifest}


# ── signing helper (Atlas never signs; used by tests/tooling) ──

def _tar_add(tf: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mtime = 0
    tf.addfile(info, io.BytesIO(data))


def build_package(manifest: Dict[str, Any], code_files: Dict[str, bytes],
                  private_key: Ed25519PrivateKey,
                  key_id: Optional[str] = None) -> bytes:
    """Build a signed .atp blob. code_files keys may omit the code/ prefix."""
    if key_id and "signer_key_id" not in manifest:
        manifest = {**manifest, "signer_key_id": key_id}
    manifest_bytes = json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8")
    normalized = [
        (p if p.startswith("code/") else f"code/{p}", d)
        for p, d in code_files.items()
    ]
    sig_b64 = base64.b64encode(
        private_key.sign(package_digest(manifest_bytes, normalized))).decode()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        _tar_add(tf, "manifest.json", manifest_bytes)
        _tar_add(tf, "signature.sig", sig_b64.encode("ascii"))
        for path, data in sorted(normalized):
            _tar_add(tf, path, data)
    return buf.getvalue()


def public_key_b64(private_key: Ed25519PrivateKey) -> str:
    return base64.b64encode(
        private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode()


# ── install flow (verify -> register -> audit event) ──

def install_package(blob: bytes, key_id: Optional[str] = None,
                    actor: str = "atlas") -> Dict[str, Any]:
    """Verify + register a package. Emits the tool.package.* fabric events."""
    result = verify_package(blob, key_id=key_id)
    if not result["ok"]:
        event_store.emit(
            "tool.package.rejected",
            payload={"reason": result["reason"],
                     "signer_key_id": result.get("signer_key_id"),
                     "package_hash": result.get("package_hash")},
            actor=actor,
        )
        return result
    manifest = result["manifest"]
    rec = package_registry.register(manifest, result["package_hash"],
                                    result["signer_key_id"])
    event_store.emit(
        "tool.package.installed",
        payload={"package_hash": result["package_hash"],
                 "signer_key_id": result["signer_key_id"],
                 "tool_name": manifest["name"],
                 "version": manifest.get("version")},
        actor=actor,
    )
    return {**result, "tool_name": manifest["name"],
            "version": manifest.get("version"), "installed_at": rec["installed_at"]}


def install_package_b64(blob_b64: Any, key_id: Optional[str] = None,
                        actor: str = "atlas") -> Dict[str, Any]:
    """Endpoint entrypoint: request body carries the package as base64."""
    if not isinstance(blob_b64, str) or not blob_b64:
        result = _reject("request body must include a base64 'blob' field")
        event_store.emit("tool.package.rejected",
                         payload={"reason": result["reason"],
                                  "signer_key_id": key_id, "package_hash": None},
                         actor=actor)
        return result
    try:
        blob = base64.b64decode(blob_b64, validate=True)
    except (binascii.Error, ValueError):
        result = _reject("invalid base64 in 'blob' field")
        event_store.emit("tool.package.rejected",
                         payload={"reason": result["reason"],
                                  "signer_key_id": key_id, "package_hash": None},
                         actor=actor)
        return result
    return install_package(blob, key_id=key_id, actor=actor)


def installed_catalog() -> List[Dict[str, Any]]:
    """Catalog entries of installed packages, with revocation re-checked."""
    return package_registry.catalog_entries(trust_store)


# Module-level singletons (read at call time so tests can substitute
# ephemeral trust stores / registries via monkeypatch).
trust_store = TrustStore()
package_registry = PackageRegistry()
