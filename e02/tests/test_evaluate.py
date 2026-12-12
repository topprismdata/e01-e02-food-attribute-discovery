import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from evaluate import evaluate_facts

REFN = r"D:/projects/e01/reference_normative.jsonl"
FREEZE = r"D:/projects/e01/reference_normative_freeze.json"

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
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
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
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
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
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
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
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
        m = evaluate_facts(facts, ref, self.attrs)
        self.assertGreaterEqual(m["abstentions"], 1)
        self.assertEqual(m["asserted_pred"], 2)

if __name__ == "__main__":
    unittest.main()
