import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from evaluate import evaluate_facts

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

def setup_facts(rows):
    attrs = adapt_ontology(load_ontology(REFN, FREEZE))
    snap = build_snapshot(rows)
    facts, _ev, _log = extract_facts(snap, attrs)
    return attrs, facts

ROWS = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
         "description": "Low fat", "specifications": "Sugar Free"}]

class TestEvaluate(unittest.TestCase):
    def setUp(self):
        self.attrs, self.facts = setup_facts(ROWS)

    def test_kt18_alternative_evidence_denominator_stable(self):
        ref = [
            {"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "999g"},
            {"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"},
        ]
        m = evaluate_facts(self.facts, ref, self.attrs)
        self.assertEqual(m["gold_units"], 2)
        self.assertEqual(m["tp"], 1)
        self.assertEqual(m["recall"], 0.5)

    def test_basis_mismatch_no_match(self):
        _a, facts = setup_facts([{"product_id": "P1.PH", "product_name": "Alpha Milk",
                                  "description": "", "specifications": "Protein 3.2g per 100g"}])
        protein = [f for f in facts if f["attribute_id"] == "food.protein"]
        self.assertTrue(protein)
        gold = [dict(protein[0])]
        pred = [dict(protein[0])]
        pred[0]["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        m = evaluate_facts(pred, gold, self.attrs)
        self.assertEqual(m["tp"], 0)

    def test_two_basis_facts_both_match(self):
        _a, facts = setup_facts([{"product_id": "P1.PH", "product_name": "Alpha Milk",
                                  "description": "", "specifications": "Protein 3.2g per 100g"}])
        protein = [f for f in facts if f["attribute_id"] == "food.protein"][0]
        gold_a = dict(protein); gold_a["fact_id"] = "G1"
        gold_b = dict(protein); gold_b["fact_id"] = "G2"
        gold_b["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        gold_b["normalized_value"] = "8"
        pred_a = dict(protein)
        pred_b = dict(protein); pred_b["fact_id"] = "FX2"
        pred_b["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        pred_b["normalized_value"] = "8"
        pred_b["value"] = {"type": "DECIMAL", "decimal": "8"}
        m = evaluate_facts([pred_a, pred_b], [gold_a, gold_b], self.attrs)
        self.assertEqual(m["tp"], 2)

    def test_kt19_empty_pred_is_na_not_pass(self):
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        m = evaluate_facts([], ref, self.attrs)
        self.assertIsNone(m["precision"])
        self.assertEqual(m["recall"], 0.0)
        self.assertIsNone(m["f1"])

    def test_kt19_empty_both_is_na(self):
        m = evaluate_facts([], [], self.attrs)
        self.assertIsNone(m["precision"])
        self.assertIsNone(m["recall"])
        self.assertIsNone(m["f1"])

    def test_kt19_duplicates_not_double_counted(self):
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        dup = copy.deepcopy(self.facts)
        net = [f for f in dup if f["attribute_id"] == "food.net_mass"][0]
        clone = copy.deepcopy(net)
        clone["fact_id"] = "FA-CLONE"
        dup.append(clone)
        m = evaluate_facts(dup, ref, self.attrs)
        self.assertEqual(m["tp"], 1)

    def test_format_failure_excluded_and_counted(self):
        bad = copy.deepcopy(self.facts)
        del bad[0]["fact_id"]
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        m = evaluate_facts(bad, ref, self.attrs)
        self.assertEqual(m["format_failures"], 1)

    def test_abstentions_separate(self):
        import copy as _copy
        facts = _copy.deepcopy(self.facts)
        for f in facts:
            if f["attribute_id"] == "food.sugar_claim":
                f["status"] = "PARTIAL"
                f.pop("value", None)
                f["normalized_value"] = None
                f["unknown_reasons"] = ["CLAIM_TEXT_ONLY"]
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        m = evaluate_facts(facts, ref, self.attrs)
        self.assertGreaterEqual(m["abstentions"], 1)
        self.assertEqual(m["asserted_pred"], 2)

    def test_cross_product_swap_no_match(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred_b = copy.deepcopy(net)
        pred_b["fact_id"] = "FA-P2"
        pred_b["product_id"] = "P2.PH"
        pred_b["subject_id"] = "P2.PH:PRODUCT"
        pred_b["normalized_value"] = "999"
        pred_b["value"] = {"type": "DECIMAL", "decimal": "999"}
        ref = [
            {"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "999g"},
            {"product_id": "P2.PH", "attribute_id": "food.net_mass", "source_span": "500g"},
        ]
        m = evaluate_facts([net, pred_b], ref, self.attrs)
        self.assertEqual(m["tp"], 0)

    def test_same_value_different_subjects_are_two_units(self):
        _a, facts = setup_facts([{"product_id": "P1.PH", "product_name": "Alpha Milk",
                                  "description": "", "specifications": "Protein 3.2g per 100g"}])
        prot = [f for f in facts if f["attribute_id"] == "food.protein"][0]
        gold_a = dict(prot); gold_a["subject_id"] = "P1.PH:PKG_A"
        gold_b = dict(prot); gold_b["subject_id"] = "P1.PH:PKG_B"
        pred_a = dict(prot); pred_a["subject_id"] = "P1.PH:PKG_A"
        pred_b = dict(prot); pred_b["fact_id"] = "FX-B"; pred_b["subject_id"] = "P1.PH:PKG_B"
        m = evaluate_facts([pred_a, pred_b], [gold_a, gold_b], self.attrs)
        self.assertEqual(m["gold_units"], 2)
        self.assertEqual(m["tp"], 2)

    def test_same_value_different_basis_are_two_units(self):
        _a, facts = setup_facts([{"product_id": "P1.PH", "product_name": "Alpha Milk",
                                  "description": "", "specifications": "Protein 3.2g per 100g"}])
        prot = [f for f in facts if f["attribute_id"] == "food.protein"][0]
        gold_a = dict(prot)
        gold_b = dict(prot)
        gold_b["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        pred_a = dict(prot)
        pred_b = dict(prot); pred_b["fact_id"] = "FX-B"
        pred_b["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        m = evaluate_facts([pred_a, pred_b], [gold_a, gold_b], self.attrs)
        self.assertEqual(m["gold_units"], 2)
        self.assertEqual(m["tp"], 2)

    def test_raw_correct_but_normalized_wrong_no_match(self):
        net = [copy.deepcopy(f) for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        net["normalized_value"] = "600"
        net["value"] = {"type": "DECIMAL", "decimal": "600"}
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        m = evaluate_facts([net], ref, self.attrs)
        self.assertEqual(m["tp"], 0)

    def test_unit_wrong_scale_no_match(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred = copy.deepcopy(net)
        pred["normalized_value"] = "500"; pred["unit"] = "kg"
        pred["value"] = {"type": "DECIMAL", "decimal": "500"}
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        self.assertEqual(evaluate_facts([pred], gold, self.attrs)["tp"], 0)

    def test_unit_equivalent_conversion_matches(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred = copy.deepcopy(net)
        pred["normalized_value"] = "0.5"; pred["unit"] = "kg"
        pred["value"] = {"type": "DECIMAL", "decimal": "0.5"}
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        self.assertEqual(evaluate_facts([pred], gold, self.attrs)["tp"], 1)

    def test_unit_wrong_dimension_no_match(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred = copy.deepcopy(net)
        pred["normalized_value"] = "500"; pred["unit"] = "mL"
        pred["value"] = {"type": "DECIMAL", "decimal": "500"}
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g", "normalized_value": "500"}]
        self.assertEqual(evaluate_facts([pred], gold, self.attrs)["tp"], 0)

    def test_typed_decimal_overrides_raw_text(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred = copy.deepcopy(net)
        pred["raw_value"] = "500g"; pred["normalized_value"] = None
        pred["unit"] = "g"; pred["value"] = {"type": "DECIMAL", "decimal": "600"}
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
        self.assertEqual(evaluate_facts([pred], gold, self.attrs)["tp"], 0)

    def test_missing_pred_unit_against_unit_gold_no_match(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred = copy.deepcopy(net)
        pred["normalized_value"] = "500"; pred["unit"] = None
        pred["value"] = {"type": "DECIMAL", "decimal": "500"}
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass",
                 "source_span": "500g", "normalized_value": "500"}]
        self.assertEqual(evaluate_facts([pred], gold, self.attrs)["tp"], 0)

    def test_legacy_normalized_without_unit_vs_unit_span_no_match(self):
        net = [f for f in self.facts if f["attribute_id"] == "food.net_mass"][0]
        pred = copy.deepcopy(net)
        pred["normalized_value"] = "500"; pred["unit"] = None; pred["value"] = None
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
        self.assertEqual(evaluate_facts([pred], gold, self.attrs)["tp"], 0)

if __name__ == "__main__":
    unittest.main()
