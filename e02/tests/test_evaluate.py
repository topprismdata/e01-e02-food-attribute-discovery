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
        self.assertEqual(m["gold_pairs"], 1)
        self.assertEqual(m["tp"], 1)
        self.assertEqual(m["recall"], 1.0)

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
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"}]
        m = evaluate_facts(self.facts, ref, self.attrs)
        self.assertGreaterEqual(m["abstentions"], 1)
        self.assertEqual(m["asserted_pred"], 1)

if __name__ == "__main__":
    unittest.main()
