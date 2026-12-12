import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from contract_validator import validate_record

def base_fact(**kw):
    base = {"schema_version": "e02-draft-0.1", "created_version": "e02-draft-0.1",
            "recorded_time": "2026-12-12T00:00:00Z", "source_ref": "synthetic",
            "fact_id": "F1", "product_id": "P1", "subject_id": "P1:PRODUCT",
            "subject_kind": "PRODUCT", "attribute_id": "food.flavor",
            "attribute_version": "v2", "raw_value": "Strawberry",
            "normalized_value": None, "unit": None,
            "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
            "product_state": "UNKNOWN", "qualifier": "EXACT",
            "assertion_kind": "SOURCE", "evidence_ids": ["EV1"],
            "derivation_ref": None, "source_assertor": "test",
            "valid_time": None, "status": "ASSERTED", "unknown_reasons": [],
            "evidence_links": [{"evidence_id": "EV1", "relation": "SUPPORTS"}]}
    base.update(kw)
    return base

class TestTypedValues(unittest.TestCase):
    def test_enum_asserted_without_numeric_passes(self):
        rec = base_fact(value={"type": "ENUM", "canonical_id": "strawberry"})
        self.assertEqual(validate_record(rec, "candidate_fact"), [])

    def test_entity_ref_brand_asserted(self):
        rec = base_fact(attribute_id="food.brand",
                        value={"type": "ENTITY_REF", "entity_type": "BRAND", "entity_id": "acme"})
        self.assertEqual(validate_record(rec, "candidate_fact"), [])

    def test_decimal_typed_must_match_normalized(self):
        rec = base_fact(normalized_value="600",
                        value={"type": "DECIMAL", "decimal": "500"})
        self.assertIn("E_CONDITIONAL", validate_record(rec, "candidate_fact"))

    def test_range_lower_above_upper_rejected(self):
        rec = base_fact(value={"type": "RANGE", "lower": "10", "upper": "5"})
        self.assertIn("E_CONDITIONAL", validate_record(rec, "candidate_fact"))

    def test_arm_a_emits_typed_asserted_claims(self):
        attrs = adapt_ontology(load_ontology(
            str(ROOT / "e01" / "reference_normative.jsonl"),
            str(ROOT / "e01" / "reference_normative_freeze.json")))
        rows = [{"product_id": "P1.PH", "product_name": "Acme Strawberry Milk 500g",
                 "description": "Sugar Free drink", "specifications": "Ingredients: milk, sugar"}]
        facts, _ev, _log = extract_facts(build_snapshot(rows), attrs,
                                         brand_lexicon={"Acme"})
        by_attr = {f["attribute_id"]: f for f in facts}
        self.assertEqual(by_attr["food.flavor"]["status"], "ASSERTED")
        self.assertEqual(by_attr["food.flavor"]["value"]["type"], "ENUM")
        self.assertEqual(by_attr["food.brand"]["value"]["type"], "ENTITY_REF")
        self.assertEqual(by_attr["food.sugar_claim"]["status"], "ASSERTED")
        self.assertEqual(by_attr["food.ingredients"]["value"]["type"], "TEXT")
        for f in facts:
            self.assertEqual(validate_record(f, "candidate_fact"), [], f["fact_id"])

    def test_ontology_type_mismatch(self):
        from ontology import validate_typed_value
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        prot = {"attribute_id": "food.protein", "normalized_value": None,
                "value": {"type": "BOOLEAN", "value": True}}
        self.assertIn("ONTOLOGY_TYPE_MISMATCH", validate_typed_value(prot, attrs))
        brand = {"attribute_id": "food.brand", "normalized_value": "500",
                 "value": {"type": "DECIMAL", "decimal": "500"}}
        self.assertIn("ONTOLOGY_TYPE_MISMATCH", validate_typed_value(brand, attrs))
        ok = {"attribute_id": "food.protein", "normalized_value": "3",
              "value": {"type": "DECIMAL", "decimal": "3"}}
        self.assertEqual(validate_typed_value(ok, attrs), [])

    def test_generic_flavor_keyword_is_partial(self):
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        rows = [{"product_id": "P1.PH", "product_name": "Milk Flavour Drink 500g",
                 "description": "", "specifications": ""}]
        facts, _ev, _log = extract_facts(build_snapshot(rows), attrs)
        flavor = [f for f in facts if f["attribute_id"] == "food.flavor"]
        self.assertTrue(flavor)
        self.assertEqual(flavor[0]["status"], "PARTIAL")

    def test_implied_decimal_from_normalized_only(self):
        from ontology import validate_typed_value
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        brand = {"attribute_id": "food.brand", "normalized_value": "500", "value": None}
        self.assertIn("ONTOLOGY_TYPE_MISMATCH", validate_typed_value(brand, attrs))
        prot = {"attribute_id": "food.protein", "normalized_value": "3", "value": None}
        self.assertEqual(validate_typed_value(prot, attrs), [])

if __name__ == "__main__":
    unittest.main()
