"""Offline scope policy for a single trusted, current case authority revision.

Does not grant network/tool access, perform collection, or validate a legal basis.
The caller must obtain the latest persisted revision in the same authorization
transaction and enforce existing case permissions. Never use a client revision.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
import re

_ID = re.compile(r"[a-z][a-z0-9_-]{0,63}")


@dataclass(frozen=True)
class Authority:
    tenant: str
    case: str
    revision: int
    status: str
    resources: frozenset[str]
    window_start: datetime
    window_end: datetime
    approved_at: datetime
    expires_at: datetime


@dataclass(frozen=True)
class ScopeRequest:
    tenant: str
    case: str
    revision: int
    resource: str
    observed_from: datetime
    observed_until: datetime


def _id(value):
    return type(value) is str and _ID.fullmatch(value) is not None


def _revision(value):
    return type(value) is int and 0 < value < 2**31


def _utc(value):
    # The trusted adapter normalizes timestamps to UTC.
    if type(value) is not datetime:
        return False
    try:
        return value.utcoffset() == timedelta(0)
    except (ValueError, OverflowError, TypeError):
        return False


def scope_reason(authority, request, *, now):
    """Return an allow/deny reason code only; never return case or source values."""
    if type(authority) is not Authority or type(request) is not ScopeRequest:
        return "missing_scope"
    if not all(_id(v) for v in (authority.tenant, authority.case, request.tenant, request.case, request.resource)):
        return "invalid_scope"
    if not _revision(authority.revision) or not _revision(request.revision):
        return "invalid_scope"
    if (authority.tenant, authority.case, authority.revision) != (request.tenant, request.case, request.revision):
        return "scope_mismatch"
    if authority.status != "approved":
        return "not_approved"
    if (
        type(authority.resources) is not frozenset
        or not 1 <= len(authority.resources) <= 100
        or not all(_id(v) for v in authority.resources)
    ):
        return "invalid_scope"
    values = (
        now,
        authority.window_start,
        authority.window_end,
        authority.approved_at,
        authority.expires_at,
        request.observed_from,
        request.observed_until,
    )
    if not all(_utc(v) for v in values):
        return "invalid_time"
    if not authority.approved_at <= now < authority.expires_at:
        return "approval_not_current"
    if request.resource not in authority.resources:
        return "resource_not_approved"
    if not authority.window_start <= request.observed_from < request.observed_until <= authority.window_end:
        return "outside_observation_window"
    return "within_declared_scope"
