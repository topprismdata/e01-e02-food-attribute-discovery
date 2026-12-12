import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ontology import (load_ontology, adapt_ontology, scored_attribute_ids,
                      is_applicable, parent_of, children_of, build_adapter_report)

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

class TestScoring(unittest.TestCase):
    def setUp(self):
        self.bundle = load_ontology(REFN, FREEZE)
        self.attrs = adapt_ontology(self.bundle)

    def test_tc01_structural_parent_never_scored_alone(self):
        self.assertEqual(scored_attribute_ids(["food.net_content"]), [])
        self.assertEqual(scored_attribute_ids(["food.net_content", "food.net_mass"]), ["food.net_mass"])

    def test_tc02_contextual_parent_scored_alone(self):
        self.assertEqual(scored_attribute_ids(["food.flavor"]), ["food.flavor"])

    def test_parent_children_maps(self):
        self.assertEqual(parent_of("food.net_mass"), "food.net_content")
        self.assertEqual(sorted(children_of("food.net_content")),
                         ["food.net_count", "food.net_mass", "food.volume"])

    def test_applicability_closed_set(self):
        self.assertTrue(is_applicable(self.attrs, "food.volume", "dairy"))
        self.assertFalse(is_applicable(self.attrs, "food.volume", "bogus_type"))

    def test_milk_ingredient_parent_relation(self):
        self.assertEqual(parent_of("food.milk_ingredient"), "food.key_ingredient")
        self.assertEqual(sorted(children_of("food.key_ingredient")), ["food.milk_ingredient"])
        self.assertEqual(scored_attribute_ids(["food.key_ingredient"]), ["food.key_ingredient"])

    def test_adapter_report(self):
        report = build_adapter_report(self.bundle, self.attrs)
        self.assertEqual(report["entry_count"], 42)
        self.assertEqual(report["adapter_approval_status"], "DRAFT_UNAPPROVED")
        self.assertGreaterEqual(report["semantic_constraint_count"], 1)

if __name__ == "__main__":
    unittest.main()
