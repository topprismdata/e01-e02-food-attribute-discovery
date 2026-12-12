import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from contract_validator import validate_record
from arm_a import extract_facts

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

ROWS = [
    {"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
     "description": "Low fat milk drink",
     "specifications": "Energy 250 kcal per 100g, Protein 3.2g, Sugar Free"},
    {"product_id": "P2.PH", "product_name": "Beta Bar 5xyz",
     "description": "", "specifications": ""},
]

class TestArmA(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot(ROWS)
        self.facts, self.evidence, self.log = extract_facts(self.snap, self.attrs)

    def _by_attr(self, aid):
        return [f for f in self.facts if f["attribute_id"] == aid]

    def test_net_mass_from_title(self):
        got = self._by_attr("food.net_mass")
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["normalized_value"], "500")
        self.assertEqual(got[0]["unit"], "g")
        self.assertEqual(got[0]["status"], "ASSERTED")

    def test_energy_per_100g_basis(self):
        got = self._by_attr("food.energy")
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["normalized_value"], "250")
        self.assertEqual(got[0]["basis"]["kind"], "PER_100G_OR_100ML")

    def test_protein_and_claims(self):
        self.assertEqual(self._by_attr("food.protein")[0]["normalized_value"], "3.2")
        self.assertEqual(len(self._by_attr("food.sugar_claim")), 1)
        self.assertEqual(len(self._by_attr("food.fat_claim")), 1)

    def test_unknown_unit_no_fact(self):
        self.assertEqual([f for f in self.facts if f["product_id"] == "P2.PH"], [])

    def test_deterministic_fact_ids(self):
        facts2, _ev2, _log2 = extract_facts(build_snapshot(ROWS), self.attrs)
        self.assertEqual([f["fact_id"] for f in self.facts],
                         [f["fact_id"] for f in facts2])

    def test_all_facts_t04_valid(self):
        for fact in self.facts:
            self.assertEqual(validate_record(fact, "candidate_fact"), [], fact["fact_id"])

    def test_brand_lexicon_match(self):
        rows = [{"product_id": "P9.PH", "product_name": "Acme Strawberry Milk 500g",
                 "description": "", "specifications": "Packed in a box"}]
        facts, _ev, _log = extract_facts(build_snapshot(rows), self.attrs,
                                         brand_lexicon={"Acme", "Beta"})
        by_attr = {f["attribute_id"] for f in facts}
        self.assertIn("food.brand", by_attr)
        self.assertIn("food.flavor", by_attr)
        self.assertIn("food.packaging_type", by_attr)

    def test_net_mass_inline_multipack_label(self):
        rows = [
            {"product_id": "P3.PH", "product_name": "Pasta Sauce (3x500g)", "description": "", "specifications": ""},
            {"product_id": "P4.PH", "product_name": "Mug Cake Mix 50g (1 serving)", "description": "", "specifications": ""},
            {"product_id": "P5.PH", "product_name": "Gạo Khối lượng tịnh : 1kg", "description": "", "specifications": ""},
        ]
        facts, _ev, _log = extract_facts(build_snapshot(rows), self.attrs)
        by_product = {f["product_id"]: f for f in facts if f["attribute_id"] == "food.net_mass"}
        self.assertEqual(by_product["P3.PH"]["normalized_value"], "1500")
        self.assertEqual(by_product["P4.PH"]["normalized_value"], "50")
        self.assertEqual(by_product["P5.PH"]["normalized_value"], "1000")

    def test_storage_bare_keywords(self):
        rows = [
            {"product_id": "P6.PH", "product_name": "Tea", "description": "",
             "specifications": "Storage: cool dry place"},
            {"product_id": "P7.PH", "product_name": "Trà", "description": "",
             "specifications": "bảo quản nơi khô ráo"},
        ]
        facts, _ev, _log = extract_facts(build_snapshot(rows), self.attrs)
        got = {f["product_id"] for f in facts if f["attribute_id"] == "food.storage_conditions"}
        self.assertEqual(got, {"P6.PH", "P7.PH"})

    def test_volume_inline_and_form_in_specs(self):
        rows = [
            {"product_id": "P8.PH", "product_name": "Olive Oil 250ml (Assorted)",
             "description": "", "specifications": "Flour type: rice flour"},
            {"product_id": "P9.PH", "product_name": "Fiesta Coconut Milk 100% Fresh",
             "description": "Made from handpicked almonds",
             "specifications": "Cooking instructions: boil for 5 minutes"},
        ]
        facts, _ev, _log = extract_facts(build_snapshot(rows), self.attrs)
        by_attr = {(f["product_id"], f["attribute_id"]) for f in facts}
        self.assertIn(("P8.PH", "food.volume"), by_attr)
        self.assertIn(("P8.PH", "food.form"), by_attr)
        self.assertIn(("P9.PH", "food.key_ingredient"), by_attr)
        self.assertIn(("P9.PH", "food.preparation_method"), by_attr)

    def test_round4_patterns(self):
        rows = [
            {"product_id": "Q1.PH", "product_name": "Gạo nấu cháo cho bé",
             "description": "", "specifications": "Country of Origin: Thailand"},
            {"product_id": "Q2.PH", "product_name": "Sữa yến mạch Oatside",
             "description": "Ingredients Maltose, sugar", "specifications": ""},
            {"product_id": "Q3.PH", "product_name": "Cereal Bar Multipack 4x23.5g",
             "description": "", "specifications": ""},
        ]
        facts, _ev, _log = extract_facts(build_snapshot(rows), self.attrs)
        got = {(f["product_id"], f["attribute_id"]) for f in facts}
        self.assertIn(("Q1.PH", "food.preparation_method"), got)
        self.assertIn(("Q1.PH", "food.origin_country"), got)
        self.assertIn(("Q2.PH", "food.grain_type"), got)
        self.assertIn(("Q2.PH", "food.ingredients"), got)
        q3 = [f for f in facts if f["product_id"] == "Q3.PH" and f["attribute_id"] == "food.net_count"]
        self.assertEqual(q3[0]["normalized_value"], "4")

if __name__ == "__main__":
    unittest.main()
