"""Offline review of two sign-offs. Does not authorize or send a disclosure."""
import re
from dataclasses import dataclass

_ID = re.compile(r"[A-Za-z0-9_-]{1,80}", re.ASCII)
_DIGEST = re.compile(r"[0-9a-f]{64}", re.ASCII)
_MAX_AGE = 24 * 60 * 60
_RANK = {"viewer": 0, "operator": 1, "admin": 2, "owner": 3}
_MINIMUM = {"reviewer": 1, "supervisor": 2}


@dataclass(frozen=True)
class Disclosure:
    tenant: str
    case: str
    revision: int
    artifact_sha256: str
    target: str


@dataclass(frozen=True)
class Human:
    subject: str
    human_id: str
    tenant: str
    dashboard_role: str
    court_grants: frozenset[str]
    security_epoch: int
    active: bool
    named_human: bool


@dataclass(frozen=True)
class SignOff:
    disclosure: Disclosure
    principal: Human
    lane: str
    approved_at: int
    expires_at: int


def _opaque(value):
    return isinstance(value, str) and _ID.fullmatch(value) is not None


def _uint(value):
    return type(value) is int and 0 <= value < 2**63


def _valid_disclosure(value):
    return (
        type(value) is Disclosure
        and all(_opaque(item) for item in (value.tenant, value.case, value.target))
        and _uint(value.revision)
        and isinstance(value.artifact_sha256, str)
        and _DIGEST.fullmatch(value.artifact_sha256) is not None
    )


def _valid_human(value, disclosure, lane):
    return (
        type(value) is Human
        and _opaque(value.subject)
        and _opaque(value.human_id)
        and value.tenant == disclosure.tenant
        and _uint(value.security_epoch)
        and value.active is True
        and value.named_human is True
        and isinstance(value.dashboard_role, str)
        and _RANK.get(value.dashboard_role, -1) >= _MINIMUM[lane]
        and type(value.court_grants) is frozenset
        and lane in value.court_grants
    )


def has_two_signoffs(disclosure, signoffs, current_humans, *, now):
    """Validate trusted audit records and current principal snapshots, fail closed.

    All inputs must originate from trusted app state, never request or model
    payloads. A true result satisfies only the four-eyes condition. The caller
    would still need case policy, redaction, audit and release authorization.
    """
    if not _valid_disclosure(disclosure) or not _uint(now):
        return False
    if type(signoffs) is not tuple or len(signoffs) != 2 or type(current_humans) is not dict:
        return False
    lanes, people, subjects = set(), set(), set()
    for row in signoffs:
        if (
            type(row) is not SignOff
            or not _valid_disclosure(row.disclosure)
            or row.disclosure != disclosure
            or not isinstance(row.lane, str)
            or row.lane not in _MINIMUM
            or row.lane in lanes
            or not _uint(row.approved_at)
            or not _uint(row.expires_at)
            or not row.approved_at <= now < row.expires_at
            or not 0 < row.expires_at - row.approved_at <= _MAX_AGE
        ):
            return False
        signed = row.principal
        if not _valid_human(signed, disclosure, row.lane):
            return False
        current = current_humans.get(signed.subject)
        if (
            not _valid_human(current, disclosure, row.lane)
            or current != signed
            or signed.subject in subjects
            or signed.human_id in people
        ):
            return False
        lanes.add(row.lane)
        people.add(signed.human_id)
        subjects.add(signed.subject)
    return lanes == set(_MINIMUM)
