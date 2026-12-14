from copy import deepcopy
import unittest

from core.court.bundle_manifest import build_draft, manifest_commitment, verify_manifest


class BundleManifestTest(unittest.TestCase):
    def setUp(self):
        self.manifest = build_draft([{"kind": "budget", "count": 3},
                                     {"kind": "checker", "count": 1}], ("a" * 64,))
        self.anchor = manifest_commitment(self.manifest)

    def test_deterministic(self):
        self.assertEqual(self.manifest, build_draft([{"count": 3, "kind": "budget"},
                                                     {"count": 1, "kind": "checker"}], ("a" * 64,)))
        self.assertTrue(verify_manifest(self.manifest, self.anchor))

    def test_edited_removed_reordered_or_reanchored_records_fail(self):
        for fn in (lambda m: m["events"][0].update(count=4),
                   lambda m: m["events"].pop(),
                   lambda m: m["events"].reverse(),
                   lambda m: m["evidence_digests"].clear(),
                   lambda m: m.update(omitted=[])):
            with self.subTest(fn=fn):
                mutated = deepcopy(self.manifest)
                fn(mutated)
                self.assertFalse(verify_manifest(mutated, self.anchor))
        replacement = build_draft([{"kind": "budget", "count": 4}])
        self.assertFalse(verify_manifest(replacement, self.anchor))

    def test_no_free_text_or_type_coercion(self):
        for row in ({"kind": "message", "count": 1, "text": "synthetic"},
                    {"kind": "message", "count": True},
                    {"kind": "unknown", "count": 1}):
            with self.subTest(row=row), self.assertRaises(ValueError):
                build_draft([row])
        mutated = deepcopy(self.manifest)
        mutated["events"][0]["seq"] = False
        self.assertFalse(verify_manifest(mutated, self.anchor))

    def test_bad_anchor_and_unapproved_fields(self):
        self.assertFalse(verify_manifest(self.manifest, None))
        mutated = deepcopy(self.manifest)
        mutated["report"] = "synthetic"
        self.assertFalse(verify_manifest(mutated, self.anchor))
