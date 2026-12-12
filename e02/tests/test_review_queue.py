import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from review_queue import build_review_queue

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

ROWS = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
         "description": "Low fat", "specifications": "Sugar Free"}]

class TestReviewQueue(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot(ROWS)
        self.facts, _ev, _log = extract_facts(self.snap, self.attrs)

    def test_fp_and_fn_tasks_blind(self):
        ref = [
            {"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"},
            {"product_id": "P1.PH", "attribute_id": "food.sodium", "source_span": "5mg"},
        ]
        queue = build_review_queue(self.facts, ref, self.snap)
        kinds = {(t["kind"], t["attribute_id"]) for t in queue}
        self.assertIn(("FALSE_POSITIVE", "food.sugar_claim"), kinds)
        self.assertIn(("FALSE_NEGATIVE", "food.sodium"), kinds)
        for task in queue:
            self.assertIsNone(task["verdict"])
            self.assertIsNone(task["reviewer"])
            self.assertIsNone(task["minutes"])
            self.assertNotIn("source_span", task)
            self.assertTrue(task["product_texts"]["title"])

    def test_deterministic_task_ids(self):
        ref = [{"product_id": "P1.PH", "attribute_id": "food.sodium", "source_span": "5mg"}]
        a = build_review_queue(self.facts, ref, self.snap)
        b = build_review_queue(self.facts, ref, self.snap)
        self.assertEqual([t["task_id"] for t in a], [t["task_id"] for t in b])

if __name__ == "__main__":
    unittest.main()
