# Draft case manifest, #1942

This is only an offline, local projection and verifier. It neither exports from
the case ledger nor gives disclosure permission. Its list of omissions is part
of the committed manifest. By design, it never accepts raw evidence, case names,
free text, actors or original proof-log records. Evidence digests are optional
and empty by default: even a digest may disclose low-entropy information or
permit correlation, so admit it only after independent human review. Counts and
their order may also be sensitive.

Before external release, the tenant-scoped exporter must produce an allowlisted
projection, review it with the existing authorized human sign-off path, and
bind approval to the exact commitment and authorized recipient. Any material
redaction or version change invalidates prior approval. A mismatch or missing
sign-off fails closed. A receiver must get the expected commitment through an
independently trusted channel, not from inside the bundle. A commitment verifies
integrity relative to the separately trusted digest. It does not prove truth,
completeness of the original case, permission to disclose, or who generated the
data. An attacker can rewrite and recompute a self-contained hash chain.

The projection's v1 hash chain deliberately differs from the future native
proof log (#1882): verifying this chain does not replay or authenticate that
log. Wiring to the ledger, reviewed report/messages, versions, source chain,
authorized original files, packaging and a release workflow remain separate
steps. Run `python -m unittest discover -s tests -p 'test_court_bundle_manifest.py'`
with synthetic fixtures only.
