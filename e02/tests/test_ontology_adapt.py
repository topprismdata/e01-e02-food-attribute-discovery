import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ontology import load_ontology, adapt_ontology
from contract_validator import validate_record

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

class TestAdapt(unittest.TestCase):
    def setUp(self):
        self.bundle = load_ontology(REFN, FREEZE)
        self.attrs = adapt_ontology(self.bundle)

    def test_all_42_pass_t04_validation(self):
        self.assertEqual(len(self.attrs), 42)
        for aid, rec in self.attrs.items():
            self.assertEqual(validate_record(rec, "ontology"), [], aid)

    def test_risk_unassessed_not_requirement(self):
        rec = self.attrs["food.brand"]
        self.assertEqual(rec["risk_policy"]["status"], "UNASSESSED")
        self.assertEqual(rec["risk_policy"]["requirement_level"], "required")
        self.assertEqual(self.bundle["attributes"]["food.brand"]["requirement_level"], "required")

    def test_net_mass_mapping_and_is_a(self):
        rec = self.attrs["food.net_mass"]
        self.assertEqual(rec["canonical_unit"], "g")
        self.assertEqual(rec["dimension"], "mass")
        self.assertEqual(rec["allowed_units"], ["mg", "g", "kg"])
        rels = {(r["relation"], r["target_attribute_id"]) for r in rec["relations"]}
        self.assertIn(("IS_A", "food.net_content"), rels)

    def test_draft_status_fields(self):
        rec = self.attrs["food.net_content"]
        self.assertEqual(rec["status"], "DRAFT_UNAPPROVED")
        self.assertIsNone(rec["approval_ref"])

if __name__ == "__main__":
    unittest.main()
