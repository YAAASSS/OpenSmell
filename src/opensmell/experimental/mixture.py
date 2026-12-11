"""Experimental authored mass-parts composition; no rendering or odor inference.

RFC-0019 is an application convention, not a registered Core scheme. Exact
component documents survive opaque consumers. Hashes detect staleness, not truth.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from uuid import UUID

from .._json import decode_bytes
from ..validation import validate_document

SCHEME = {"id": "org.opensmell.experimental.mixture.mass-parts", "version": "0.1"}
LIMIT = 1_048_576
COMPONENT_LIMIT = 128 * 1024


def _document(raw, limit):
    if not isinstance(raw, bytes) or len(raw) > limit:
        raise ValueError("document must be bounded bytes")
    doc = decode_bytes(raw)
    validate_document(doc)
    return doc


def _id(value):
    if not isinstance(value, str) or not value.startswith("urn:uuid:"):
        raise ValueError("mixture ID must be a UUID URN")
    UUID(value[9:])
    return value


def _parts(value):
    # Exact caller decimal string, up to 12 integer and 12 fractional digits.
    # No exponent, float coercion, normalization, unit conversion or rounding.
    if not isinstance(value, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?", value):
        raise ValueError("mass parts must be a positive bounded decimal string")
    if not any(c in "123456789" for c in value):
        raise ValueError("mass parts must be positive")
    return value


def compose_mass_parts(components, *, odor_id):
    """Return Core0.1 bytes from ordered (Core bytes, positive decimal parts).

    2..8 distinct exact source documents and distinct source odor IDs required.
    These identities are caller assertions, not chemical equivalence. Components
    with this same reserved convention are refused (no recursive blend semantics).
    """
    if not isinstance(components, (list, tuple)) or not 2 <= len(components) <= 8:
        raise ValueError("supply 2..8 components")
    odor_id = _id(odor_id)
    entries = []
    ids, hashes = {odor_id}, set()
    for raw, parts in components:
        doc = _document(raw, COMPONENT_LIMIT)
        cid = doc["odor"]["id"]
        digest = hashlib.sha256(raw).hexdigest()
        if cid in ids or digest in hashes:
            raise ValueError("distinct component and mixture IDs/sources required")
        if any(r["scheme"]["id"] == SCHEME["id"] for r in doc["odor"]["representations"]):
            raise ValueError("nested reserved mixtures are unsupported")
        ids.add(cid)
        hashes.add(digest)
        entries.append({"odor_id": cid, "parts": _parts(parts), "source": {
            "encoding": "base64", "data": base64.b64encode(raw).decode("ascii"),
            "sha256": digest, "byte_count": len(raw)}})
    doc = {"opensmell": "0.1", "odor": {"id": odor_id, "representations": [{
        "type": "mixture", "scheme": SCHEME, "data": {
            "basis": "relative-mass-parts", "components": entries}}]}}
    validate_document(doc)
    raw = (json.dumps(doc, ensure_ascii=True, indent=2, allow_nan=False) + "\n").encode()
    if len(raw) > LIMIT:
        raise ValueError("composed document exceeds 1 MiB")
    return raw


def inspect_mass_parts(raw):
    """Revalidate the whole reserved representation and return ordered parts.

    Unknown outer fields are ignored by this view, never rewritten. Retain the
    original document for lossless transfer; the summary is not a serialization.
    """
    doc = _document(raw, LIMIT)
    reps = doc["odor"]["representations"]
    if len(reps) != 1 or reps[0]["type"] != "mixture" or reps[0]["scheme"] != SCHEME:
        raise ValueError("expected one mass-parts0.1 mixture representation")
    data = reps[0]["data"]
    if not isinstance(data, dict) or data.get("basis") != "relative-mass-parts":
        raise ValueError("unsupported amount basis")
    entries = data.get("components")
    if not isinstance(entries, list) or not 2 <= len(entries) <= 8:
        raise ValueError("supply 2..8 components")
    components = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("source"), dict):
            raise ValueError("component source required")
        source = entry["source"]
        if source.get("encoding") != "base64" or not isinstance(source.get("data"), str):
            raise ValueError("base64 source required")
        try:
            original = base64.b64decode(source["data"], validate=True)
        except (ValueError, TypeError) as error:
            raise ValueError("invalid component base64") from error
        if (type(source.get("byte_count")) is not int or len(original) != source["byte_count"]
                or hashlib.sha256(original).hexdigest() != source.get("sha256")
                or base64.b64encode(original).decode("ascii") != source["data"]):
            raise ValueError("stale component source")
        if _document(original, COMPONENT_LIMIT)["odor"]["id"] != entry.get("odor_id"):
            raise ValueError("component ID differs from retained source")
        components.append((original, entry.get("parts")))
    # Reuse all creation checks, including identities, precision and nesting.
    compose_mass_parts(components, odor_id=doc["odor"]["id"])
    return {"odor_id": doc["odor"]["id"], "basis": data["basis"], "components": [
        {"index": i, "odor_id": e["odor_id"], "parts": e["parts"],
         "sha256": e["source"]["sha256"]} for i, e in enumerate(entries)],
        "experimental": True, "physical_validation": False,
        "interpretation": "Authored relative mass parts, not fractions, measurements or actuator settings."}


def extract_component(raw, index):
    """Revalidate all components before returning exact original bytes by index."""
    summary = inspect_mass_parts(raw)
    if type(index) is not int or not 0 <= index < len(summary["components"]):
        raise ValueError("component index out of range")
    return base64.b64decode(decode_bytes(raw)["odor"]["representations"][0]["data"]["components"][index]["source"]["data"])
