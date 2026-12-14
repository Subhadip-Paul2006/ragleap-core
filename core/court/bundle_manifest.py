"""Offline draft projection verifier. No release, I/O or native proof-log replay."""
from hashlib import sha256
import json
import re

_SHA = re.compile(r"[0-9a-f]{64}", re.ASCII)
_INITIAL = "0" * 64
_MAX = 10_000
_MAX_UNITS = 10_000_000
_OMITTED = ("raw_evidence", "free_text", "actor_identifiers", "native_log", "report")


def _hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=True, allow_nan=False).encode("ascii")).hexdigest()


def _digest(value):
    return type(value) is str and _SHA.fullmatch(value) is not None


def _count(value):
    return type(value) is int and 0 <= value <= _MAX_UNITS


def _events(events):
    if type(events) is not list or len(events) > _MAX:
        raise ValueError("invalid event count")
    previous = _INITIAL
    result = []
    for seq, row in enumerate(events):
        if type(row) is not dict or set(row) != {"kind", "count"}:
            raise ValueError("unexpected event fields")
        if type(row["kind"]) is not str or row["kind"] not in ("checker", "message", "budget"):
            raise ValueError("unsupported event kind")
        if not _count(row["count"]):
            raise ValueError("invalid event count value")
        entry = {"seq": seq, "previous": previous, "kind": row["kind"], "count": row["count"]}
        previous = _hash(["ragleap-court-export-row-v1", entry])
        result.append({**entry, "digest": previous})
    return result, previous


def build_draft(events, evidence_digests=()):
    """Build a preview from explicitly selected disclosure-safe projections only.

    Do not pass original case records or any digest not independently cleared
    for disclosure. This does not validate authorization or publish anything.
    """
    if type(evidence_digests) is not tuple or len(evidence_digests) > _MAX:
        raise ValueError("invalid evidence digest collection")
    if any(not _digest(x) for x in evidence_digests) or len(set(evidence_digests)) != len(evidence_digests):
        raise ValueError("invalid or duplicate evidence digest")
    rows, head = _events(events)
    return {"version": 1, "evidence_digests": sorted(evidence_digests),
            "events": rows, "head": head, "omitted": list(_OMITTED)}


def manifest_commitment(manifest):
    """Hash a draft for later association with a separate approval record."""
    return _hash(["ragleap-court-export-manifest-v1", manifest])


def verify_manifest(manifest, expected_commitment):
    """Require an independently trusted digest; integrity is not evidentiary truth."""
    if not _digest(expected_commitment) or type(manifest) is not dict:
        return False
    try:
        if set(manifest) != {"version", "evidence_digests", "events", "head", "omitted"}:
            return False
        if type(manifest["version"]) is not int or manifest["version"] != 1:
            return False
        rows = manifest["events"]
        evidence = manifest["evidence_digests"]
        if type(rows) is not list or type(evidence) is not list or max(len(rows), len(evidence)) > _MAX:
            return False
        for row in rows:
            if type(row) is not dict or set(row) != {"seq", "previous", "kind", "count", "digest"}:
                return False
            if type(row["seq"]) is not int or not _digest(row["previous"]) or not _digest(row["digest"]):
                return False
        if not _digest(manifest["head"]) or manifest["omitted"] != list(_OMITTED):
            return False
        rebuilt = build_draft([{"kind": row["kind"], "count": row["count"]} for row in rows], tuple(evidence))
        return manifest == rebuilt and manifest_commitment(rebuilt) == expected_commitment
    except (TypeError, ValueError):
        return False
