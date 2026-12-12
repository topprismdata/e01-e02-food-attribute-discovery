import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from contract_validator import validate_record

def evidence(**kw):
    base = {"schema_version": "e02-draft-0.1", "evidence_id": "EV1",
            "source_id": "S1", "source_sha256": "a" * 64, "start": 0,
            "end": 5, "quote": "hello", "context_refs": [],
            "discovery_method": "rule", "source_group": "G1",
            "created_version": "e02-draft-0.1", "recorded_time": "2026-12-12T00:00:00Z",
            "source_ref": "synthetic"}
    base.update(kw)
    return base

class TestValidatorCore(unittest.TestCase):
    def test_valid_evidence_passes(self):
        self.assertEqual(validate_record(evidence(), "evidence"), [])

    def test_bool_span_rejected(self):
        self.assertIn("E_SPAN", validate_record(evidence(start=True), "evidence"))

    def test_quote_len_mismatch(self):
        self.assertIn("E_QUOTE_LEN", validate_record(evidence(quote="hi"), "evidence"))

    def test_bad_sha_format(self):
        self.assertIn("E_SHA_FORMAT", validate_record(evidence(source_sha256="XYZ"), "evidence"))

    def test_wrong_schema_version(self):
        self.assertIn("E_SCHEMA_VERSION", validate_record(evidence(schema_version="0.9"), "evidence"))

    def test_missing_field(self):
        rec = evidence(); del rec["quote"]
        self.assertIn("E_MISSING_FIELD", validate_record(rec, "evidence"))

if __name__ == "__main__":
    unittest.main()
