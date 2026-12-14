"""Synthetic tests for detached four-eyes checks."""
from dataclasses import replace
import unittest

from core.court.signoff import Disclosure, Human, SignOff, has_two_signoffs


class FourEyesTest(unittest.TestCase):
    def setUp(self):
        self.target = Disclosure("tenant_a", "case_1", 3, "9" * 64, "recipient_1")
        self.a = Human("account_a", "human_a", "tenant_a", "operator", frozenset({"reviewer"}), 1, True, True)
        self.b = Human("account_b", "human_b", "tenant_a", "admin", frozenset({"supervisor"}), 1, True, True)
        self.ra = SignOff(self.target, self.a, "reviewer", 100, 200)
        self.rb = SignOff(self.target, self.b, "supervisor", 103, 203)
        self.current = {self.a.subject: self.a, self.b.subject: self.b}

    def valid(self, rows=None, current=None, now=110):
        return has_two_signoffs(
            self.target,
            (self.ra, self.rb) if rows is None else rows,
            self.current if current is None else current,
            now=now,
        )

    def test_two_distinct_humans_with_separate_grants(self):
        self.assertTrue(self.valid())
        self.assertTrue(self.valid((self.rb, self.ra)))

    def test_same_human_across_two_accounts_is_not_two_approvals(self):
        alias = replace(self.b, human_id=self.a.human_id)
        self.assertFalse(self.valid((self.ra, replace(self.rb, principal=alias)),
                                    {self.a.subject: self.a, alias.subject: alias}))

    def test_same_subject_cannot_sign_both_lanes(self):
        both = replace(self.b, court_grants=frozenset({"reviewer", "supervisor"}))
        self.assertFalse(self.valid((replace(self.ra, principal=both), replace(self.rb, principal=both)),
                                    {both.subject: both}))

    def test_missing_duplicate_or_malformed_records(self):
        for rows in ((), (self.ra,), (self.ra, self.ra), (self.ra, {}), (self.ra, self.rb, self.ra)):
            with self.subTest(rows=rows):
                self.assertFalse(self.valid(rows))

    def test_snapshot_has_to_still_match(self):
        for changed in (
            replace(self.b, active=False),
            replace(self.b, security_epoch=2),
            replace(self.b, court_grants=frozenset()),
        ):
            with self.subTest(changed=changed):
                self.assertFalse(self.valid(current={self.a.subject: self.a, self.b.subject: changed}))
        self.assertFalse(self.valid(current={self.a.subject: self.a}))

    def test_shared_key_and_anonymous_owner_never_qualify(self):
        for subject in ("shared_key", "anonymous"):
            principal = replace(self.b, subject=subject, named_human=False, dashboard_role="owner")
            self.assertFalse(self.valid((self.ra, replace(self.rb, principal=principal)),
                                        {self.a.subject: self.a, subject: principal}))

    def test_scope_is_exact(self):
        for target in (
            replace(self.target, tenant="tenant_b"),
            replace(self.target, case="case_2"),
            replace(self.target, revision=4),
            replace(self.target, artifact_sha256="8" * 64),
            replace(self.target, target="recipient_2"),
        ):
            with self.subTest(target=target):
                self.assertFalse(self.valid((self.ra, replace(self.rb, disclosure=target))))

    def test_denies_future_expired_overlong_and_boolean_times(self):
        self.assertFalse(self.valid(now=102))
        self.assertFalse(self.valid(now=200))
        self.assertFalse(self.valid(now=True))
        self.assertFalse(self.valid((self.ra, replace(self.rb, expires_at=100_000))))

    def test_court_grant_and_dashboard_floor_both_required(self):
        for b in (
            replace(self.b, dashboard_role="operator"),
            replace(self.b, dashboard_role="owner", court_grants=frozenset()),
            replace(self.b, tenant="tenant_b"),
        ):
            self.assertFalse(self.valid((self.ra, replace(self.rb, principal=b)),
                                        {self.a.subject: self.a, b.subject: b}))
