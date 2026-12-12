import json, os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import contract_validator as cv

ROOT = os.path.join(os.path.dirname(__file__), "..", "contracts", "fact_schema.json")

class TestConsistency(unittest.TestCase):
    def setUp(self):
        with open(ROOT, encoding="utf-8") as fh:
            self.schema = json.load(fh)

    def test_required_lists_match(self):
        for kind, spec in self.schema["$defs"].items():
            if kind not in cv.REQUIRED:
                continue
            schema_req = [f for f in spec.get("required", []) if f not in cv.COMMON_REQUIRED]
            self.assertEqual(sorted(schema_req), sorted(cv.REQUIRED[kind]), kind)

    def test_enum_lists_match(self):
        defs = self.schema["$defs"]
        self.assertEqual(sorted(defs["candidate_fact"]["properties"]["status"]["enum"]), sorted(cv.ENUMS["status"]))
        self.assertEqual(sorted(defs["subject"]["properties"]["subject_kind"]["enum"]), sorted(cv.ENUMS["subject_kind"]))
        self.assertEqual(sorted(defs["candidate_fact"]["properties"]["assertion_kind"]["enum"]), sorted(cv.ENUMS["assertion_kind"]))
        self.assertEqual(sorted(defs["evidence_link"]["properties"]["relation"]["enum"]), sorted(cv.ENUMS["relation"]))

    def test_decimal_behavior_matches_schema_pattern(self):
        pat = self.schema["$defs"]["decimal_string"]["pattern"]
        for sample in ["500", "-0.5", "0", "01", "５００", "NaN", "1e3", ""]:
            schema_ok = re.match(pat, sample) is not None
            validator_ok = cv.check_decimal(sample) is None
            self.assertEqual(schema_ok, validator_ok, sample)

    def test_tc08_batch_reports_not_checked(self):
        out = cv.validate_batch([], "evidence")
        self.assertIn("reference_existence", out["not_checked"])
    def test_qualifier_and_basis_enums_match(self):
        defs = self.schema["$defs"]
        self.assertEqual(sorted(defs["candidate_fact"]["properties"]["qualifier"]["enum"]), sorted(cv.ENUMS["qualifier"]))
        self.assertEqual(sorted(defs["basis"]["properties"]["kind"]["enum"]), sorted(cv.ENUMS["basis_kind"]))
        self.assertEqual(sorted(defs["candidate_fact"]["properties"]["subject_kind"]["enum"]), sorted(cv.ENUMS["subject_kind"]))
        rel_items = defs["ontology"]["properties"]["relations"]["items"]
        self.assertEqual(sorted(rel_items["properties"]["relation"]["enum"]), sorted(cv.ENUMS["ontology_relation"]))

    def test_normalized_nullable_pinned(self):
        nv = self.schema["$defs"]["candidate_fact"]["properties"]["normalized_value"]
        self.assertIn({"type": "null"}, nv.get("anyOf", []))
        rec = {"schema_version": "e02-draft-0.1", "created_version": "e02-draft-0.1",
               "recorded_time": "2026-12-12T00:00:00Z", "source_ref": "synthetic",
               "fact_id": "F9", "product_id": "P1", "subject_id": "S1",
               "subject_kind": "PRODUCT", "attribute_id": "food.net_mass",
               "attribute_version": "v2", "raw_value": None, "normalized_value": None,
               "unit": None, "basis": None, "product_state": "UNKNOWN",
               "qualifier": "EXACT", "assertion_kind": "SOURCE",
               "evidence_ids": [], "derivation_ref": None, "source_assertor": "rule",
               "valid_time": None, "status": "UNKNOWN", "unknown_reasons": ["NOT_OBSERVED"],
               "evidence_links": []}
        self.assertEqual(cv.validate_record(rec, "candidate_fact"), [])

    def test_subject_quantity_range_pinned(self):
        base = {"schema_version": "e02-draft-0.1", "created_version": "e02-draft-0.1",
                "recorded_time": "2026-12-12T00:00:00Z", "source_ref": "synthetic",
                "subject_id": "S1", "product_id": "P1", "subject_kind": "PACKAGE",
                "parent_id": None, "quantity": 0, "count_unit": "bag",
                "identity_evidence_ids": ["EV1"]}
        self.assertIn("E_CONDITIONAL", cv.validate_record(base, "subject"))
        base["quantity"] = 2
        self.assertEqual(cv.validate_record(base, "subject"), [])

if __name__ == "__main__":
    unittest.main()
