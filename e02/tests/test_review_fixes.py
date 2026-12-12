import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from contract_validator import validate_record

COMMON = {"schema_version": "e02-draft-0.1", "created_version": "e02-draft-0.1",
          "recorded_time": "2026-12-12T00:00:00Z", "source_ref": "synthetic"}

def fact(**kw):
    base = dict(COMMON)
    base.update({"fact_id": "F1", "product_id": "P1", "subject_id": "S1",
            "subject_kind": "PRODUCT", "attribute_id": "food.net_mass",
            "attribute_version": "v2", "raw_value": "500g", "normalized_value": "500",
            "unit": "g", "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
            "product_state": "UNKNOWN", "qualifier": "EXACT",
            "assertion_kind": "SOURCE", "evidence_ids": ["EV1"],
            "derivation_ref": None, "source_assertor": "rule",
            "valid_time": None, "status": "ASSERTED", "unknown_reasons": [],
            "evidence_links": [{"evidence_id": "EV1", "relation": "SUPPORTS"}]})
    base.update(kw)
    return base

def evidence(**kw):
    base = dict(COMMON)
    base.update({"evidence_id": "EV1", "source_id": "S1", "source_sha256": "a" * 64,
                 "start": 0, "end": 5, "quote": "hello", "context_refs": [],
                 "discovery_method": "rule", "source_group": "G1"})
    base.update(kw)
    return base

class TestReviewFixes(unittest.TestCase):
    def test_qualifier_bogus_rejected(self):
        self.assertIn("E_ENUM", validate_record(fact(qualifier="BOGUS"), "candidate_fact"))

    def test_greater_than_without_threshold_rejected(self):
        self.assertIn("E_CONDITIONAL", validate_record(fact(qualifier="GREATER_THAN"), "candidate_fact"))

    def test_basis_quantity_null_asserted_rejected(self):
        rec = fact(basis={"kind": "PER_PACKAGE", "quantity": None, "unit": "package"})
        self.assertTrue(validate_record(rec, "candidate_fact"))

    def test_basis_missing_fields_rejected(self):
        rec = fact(basis={"kind": "PER_PACKAGE"})
        self.assertTrue(validate_record(rec, "candidate_fact"))

    def test_basis_none_partial_with_reason_passes(self):
        rec = fact(status="PARTIAL", basis=None, unknown_reasons=["BASIS_MISSING"])
        self.assertEqual(validate_record(rec, "candidate_fact"), [])

    def test_basis_string_type_error_not_crash(self):
        self.assertIn("E_TYPE", validate_record(fact(basis="PER_PACKAGE"), "candidate_fact"))

    def test_evidence_ids_int_type_error(self):
        self.assertIn("E_TYPE", validate_record(fact(evidence_ids=123), "candidate_fact"))

    def test_none_record_type_error(self):
        self.assertIn("E_TYPE", validate_record(None, "evidence"))

    def test_quote_int_type_error(self):
        self.assertIn("E_TYPE", validate_record(evidence(quote=12345), "evidence"))

    def test_unknown_key_type_error(self):
        self.assertIn("E_TYPE", validate_record(fact(surprise="x"), "candidate_fact"))

    def test_source_record_sha_format(self):
        rec = dict(COMMON)
        rec.update({"source_id": "S1", "product_id": "P1", "source_field": "title",
                    "raw_text": "x", "sha256": "XYZ", "snapshot_id": "SN1",
                    "language": "en", "origin_group": "G1"})
        self.assertIn("E_SHA_FORMAT", validate_record(rec, "source_record"))

    def test_positive_controls_all_kinds(self):
        src = dict(COMMON); src.update({"source_id": "S1", "product_id": "P1",
            "source_field": "title", "raw_text": "x", "sha256": "b" * 64,
            "snapshot_id": "SN1", "language": "en", "origin_group": "G1"})
        self.assertEqual(validate_record(src, "source_record"), [])
        prod = dict(COMMON); prod.update({"product_id": "P1", "family_id": "FAM1",
            "product_type": "dairy", "type_policy_version": "v1", "variants": [],
            "source_ids": ["S1"]})
        self.assertEqual(validate_record(prod, "product"), [])
        subj = dict(COMMON); subj.update({"subject_id": "S1", "product_id": "P1",
            "subject_kind": "PRODUCT", "parent_id": None, "quantity": 1,
            "count_unit": "package", "identity_evidence_ids": ["EV1"]})
        self.assertEqual(validate_record(subj, "subject"), [])
        ont = dict(COMMON); ont.update({"attribute_id": "food.net_mass", "version": "v2",
            "definition": "net mass", "value_type": "decimal", "dimension": "mass",
            "allowed_units": ["g"], "canonical_unit": "g",
            "basis_policy": {}, "state_policy": {}, "subject_policy": {},
            "applicability": {}, "relations": [{"relation": "IS_A",
            "target_attribute_id": "food.net_content", "target_version": "v2"}],
            "evidence_policy": {}, "risk_policy": {}, "status": "ACTIVE",
            "provenance": "expert-vl-2026-12", "approval_ref": None})
        self.assertEqual(validate_record(ont, "ontology"), [])

    def test_ontology_relation_bogus_rejected(self):
        ont = dict(COMMON); ont.update({"attribute_id": "food.net_mass", "version": "v2",
            "definition": "net mass", "value_type": "decimal", "dimension": "mass",
            "allowed_units": ["g"], "canonical_unit": "g",
            "basis_policy": {}, "state_policy": {}, "subject_policy": {},
            "applicability": {}, "relations": [{"bogus": 1}],
            "evidence_policy": {}, "risk_policy": {}, "status": "ACTIVE",
            "provenance": "expert-vl-2026-12", "approval_ref": None})
        self.assertTrue(validate_record(ont, "ontology"))

if __name__ == "__main__":
    unittest.main()
