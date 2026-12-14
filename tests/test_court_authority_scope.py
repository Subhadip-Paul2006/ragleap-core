"""Synthetic cases for Court authority gating (no connectors)."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import unittest

from core.court.authority_scope import Authority, ScopeRequest, scope_reason


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.end = self.start + timedelta(hours=1)
        self.now = self.end + timedelta(hours=1)
        self.a = Authority(
            "tenant_a", "case_a", 2, "approved", frozenset({"fixture_a"}),
            self.start, self.end, self.end, self.now + timedelta(hours=1),
        )
        self.r = ScopeRequest("tenant_a", "case_a", 2, "fixture_a", self.start, self.end)

    def result(self, a=None, r=None, now=None):
        return scope_reason(a or self.a, r or self.r, now=now or self.now)

    def test_exact_boundaries(self):
        self.assertEqual(self.result(), "within_declared_scope")
        self.assertEqual(self.result(now=self.a.expires_at), "approval_not_current")
        self.assertEqual(self.result(now=self.a.approved_at), "within_declared_scope")
        self.assertEqual(self.result(now=self.a.approved_at - timedelta(seconds=1)), "approval_not_current")

    def test_scope_isolation(self):
        for req in (replace(self.r, tenant="tenant_b"), replace(self.r, case="case_b"), replace(self.r, revision=1)):
            with self.subTest(req=req):
                self.assertEqual(self.result(r=req), "scope_mismatch")
        self.assertEqual(self.result(r=replace(self.r, resource="fixture_b")), "resource_not_approved")

    def test_missing_and_revoked(self):
        self.assertEqual(scope_reason(None, self.r, now=self.now), "missing_scope")
        self.assertEqual(self.result(a=replace(self.a, status="revoked")), "not_approved")

    def test_no_wildcards_or_bool_revision(self):
        self.assertEqual(self.result(a=replace(self.a, resources=frozenset({"*"}))), "invalid_scope")
        self.assertEqual(self.result(r=replace(self.r, revision=True)), "invalid_scope")

    def test_overruns_ignored_timezone_and_empty_intervals_fail(self):
        for req in (
            replace(self.r, observed_from=self.start - timedelta(seconds=1)),
            replace(self.r, observed_until=self.end + timedelta(seconds=1)),
            replace(self.r, observed_from=self.end),
        ):
            with self.subTest(req=req):
                self.assertEqual(self.result(r=req), "outside_observation_window")
        self.assertEqual(self.result(now=self.now.replace(tzinfo=None)), "invalid_time")
