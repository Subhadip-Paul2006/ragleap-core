# Human roles and disclosure sign-off (#1943)

This private proposal defines an **offline check only**. AI Court is not enabled;
no dashboard routes, data release, role grants or audit storage are wired.

| Court role | Proposed dashboard floor | Separate case permission |
| --- | --- | --- |
| Investigator | operator | Add evidence or ask questions within the current scope |
| Reviewer | operator | Review the report and sign the reviewer lane |
| Supervisor | admin | Sign the supervisor lane, not publish by themselves |
| Court operator | admin | Manage court settings; deployment-wide changes may require owner |

Floors are restrictions, not grants. Owner rank alone does not bypass explicit
court grants, case ACLs, scope, redaction or human consent. Only two distinct
named, active humans qualify: different account IDs backed by the same human
still count as one. Shared-key bootstrap, anonymous/open mode, service users,
models and agents do not qualify. If canonical human identity is unavailable,
deny; never merge users by an email or display name.

Outputs identifying someone or their whereabouts default to private; unknown
sensitivity must be treated as private. Approvals bind tenant, case, exact
revision, digest of the final redacted bytes, and the authorized destination
reference. Change any of these and collect fresh decisions. Verify current
principal, case grants and invalidation epochs and reject inactive, missing,
expired, future-dated or overly long approvals. The adapter must revoke the
epoch transactionally when security-relevant authorization changes. No content,
recipient addresses, location or credentials go into approval audit fields.

Before adding a real release route, obtain review of the role mapping and define
a single transaction or durable outbox transition that checks latest scope and
revocation, consumes the approval pair once, and records who/when/which lane
in the proof log (#1882). Never treat a true predicate as permission to send.
End-to-end tests must prove revoked approvals cannot race a release, stale
results cannot be resubmitted, and failed audit recording leaves output private.

Run synthetic validator tests:
`python -m unittest discover -s tests -p test_court_signoff.py -v`.
