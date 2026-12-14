# Court case authority checks (#1941)

This is an offline policy check for synthetic resources, not an authorization to
collect data. Nothing calls it from a route, connector, runner or export.
It is only one slice of #1941 and does not close the issue.

The caller must supply the latest append-only authority revision for the same
tenant and case, from trusted state. Deny an invalid, mismatched, revoked,
not-yet-approved or expired revision; exact internal resource IDs are required.
The requested interval must be nonempty and contained in the half-open approved
interval. Do not read or write resource data when the check denies. Reason codes
contain no submitted IDs or case text. A positive result does not bypass the
normal approval gate or decide whether a stated purpose is lawful.

Before wiring anything, review an additive PostgreSQL schema for case authority
revisions, per-tenant RLS, transactionally serialized revisions, and proof-log
records for approvals and refusals. No default tenant fallback or prior-approval
fallback is allowed. The adapter must not trust revisions supplied by a client
and must fence stale decisions at the actual use boundary. Export needs its own
approved redaction and disclosure checks.

Suggested synthetic test: `python -m unittest discover -s tests -p test_court_authority_scope.py -v`.
