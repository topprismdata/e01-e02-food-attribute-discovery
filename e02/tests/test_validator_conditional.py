import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from contract_validator import validate_record

def fact(**kw):
    base = {"schema_version": "e02-draft-0.1", "created_version": "e02-draft-0.1",
            "recorded_time": "2026-12-12T00:00:00Z", "source_ref": "synthetic",
            "fact_id": "F1", "product_id": "P1", "subject_id": "S1",
            "subject_kind": "PRODUCT", "attribute_id": "food.net_mass",
            "attribute_version": "v2", "raw_value": "500g", "normalized_value": "500",
            "unit": "g", "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
            "product_state": "UNKNOWN", "qualifier": "EXACT",
            "assertion_kind": "SOURCE", "evidence_ids": ["EV1"],
            "derivation_ref": None, "source_assertor": "rule",
            "valid_time": None, "status": "ASSERTED", "unknown_reasons": [],
            "evidence_links": [{"evidence_id": "EV1", "relation": "SUPPORTS"}]}
    base.update(kw)
    return base

class TestConditional(unittest.TestCase):
    def test_tc01_publish_status_rejected(self):
        self.assertIn("E_ENUM", validate_record(fact(status="PUBLISH"), "candidate_fact"))

    def test_tc02_partial_with_reason_passes(self):
        rec = fact(status="PARTIAL", unknown_reasons=["BASIS_MISSING"])
        self.assertEqual(validate_record(rec, "candidate_fact"), [])

    def test_tc03_unknown_without_reason_rejected(self):
        rec = fact(status="UNKNOWN", normalized_value=None, evidence_ids=[], unknown_reasons=[])
        self.assertIn("E_NULL_WITHOUT_REASON", validate_record(rec, "candidate_fact"))

    def test_tc05_computed_without_derivation_rejected(self):
        self.assertIn("E_CONDITIONAL", validate_record(fact(assertion_kind="COMPUTED"), "candidate_fact"))

    def test_tc06_range_without_bounds_rejected(self):
        self.assertIn("E_CONDITIONAL", validate_record(fact(qualifier="RANGE"), "candidate_fact"))

    def test_links_mismatch_rejected(self):
        rec = fact(evidence_links=[{"evidence_id": "EV9", "relation": "SUPPORTS"}])
        self.assertIn("E_EVIDENCE_IDS", validate_record(rec, "candidate_fact"))

    def test_unicode_digit_decimal_rejected(self):
        self.assertIn("E_DECIMAL", validate_record(fact(normalized_value="５００"), "candidate_fact"))

if __name__ == "__main__":
    unittest.main()
