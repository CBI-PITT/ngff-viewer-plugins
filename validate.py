#!/usr/bin/env python3
"""Validate the registry: JSON shape, capability classes, artifact URL + hash pins, and the
ed25519 signature against keys/registry.pub. Runs in CI on every push/PR (no secrets)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

CAPS = {"io:read", "io:read:siblings", "net:https", "net:lan"}
KINDS = {"reader", "annotation", "feature"}

root = Path(__file__).resolve().parent
errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


index = json.loads((root / "registry.json").read_text(encoding="utf-8"))
if index.get("schema") != 1:
    fail(f"registry.json: schema {index.get('schema')!r} (1 expected)")
seen: set[str] = set()
for e in index.get("plugins", []):
    pid = e.get("id", "")
    if not pid or pid in seen:
        fail(f"registry.json: duplicate/empty id {pid!r}")
    seen.add(pid)
    if e.get("kind") not in KINDS:
        fail(f"{pid}: kind {e.get('kind')!r}")
    for c in e.get("capabilities", []):
        if c not in CAPS:
            fail(f"{pid}: unknown capability {c!r}")
    wasm = e.get("wasm")
    if wasm is None:
        fail(f"{pid}: published entries need a wasm artifact in this index")
        continue
    url = wasm.get("url", "")
    if not (url.startswith("https://") or url.startswith("file://")):
        fail(f"{pid}: artifact URL must be https (or file)")
    sha = wasm.get("sha256", "")
    if len(sha) != 64 or any(ch not in "0123456789abcdef" for ch in sha):
        fail(f"{pid}: sha256 must be 64 lowercase hex characters")
    if e.get("abi") is None:
        fail(f"{pid}: wasm entries must declare abi")

sig_doc = json.loads((root / "registry.json.sig").read_text(encoding="utf-8"))
pub = (root / "keys" / "registry.pub").read_text(encoding="utf-8").strip()
if sig_doc.get("alg") != "ed25519":
    fail(f"signature: alg {sig_doc.get('alg')!r} (ed25519 expected)")
if sig_doc.get("key", "").lower() != pub.lower():
    fail("signature: the signing key does not match keys/registry.pub")
try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub))
    key.verify(bytes.fromhex(sig_doc["sig"]), (root / "registry.json").read_bytes())
except Exception as e:  # noqa: BLE001 - any verification failure is fatal
    fail(f"signature: verification failed ({e})")

# every published metadata entry must appear in the index with the same version
for p in sorted((root / "plugins").glob("*.json")):
    meta = json.loads(p.read_text(encoding="utf-8"))
    e = next((x for x in index.get("plugins", []) if x.get("id") == meta.get("id")), None)
    if e is None:
        continue  # unpublished metadata is allowed
    if e.get("version") != meta.get("version"):
        fail(f"{p.name}: index version {e.get('version')!r} != metadata {meta.get('version')!r}")
    if e.get("capabilities", []) != meta.get("capabilities", []):
        fail(f"{p.name}: index capabilities differ from the reviewed metadata")

if errors:
    print("registry validation FAILED:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"registry validation OK: {len(index.get('plugins', []))} published plugin(s)")
