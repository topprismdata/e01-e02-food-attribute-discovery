import copy, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from gate import gate_facts

REFN = r"D:/projects/e01/reference_normative.jsonl"
FREEZE = r"D:/projects/e01/reference_normative_freeze.json"

def extract(rows):
    attrs = adapt_ontology(load_ontology(REFN, FREEZE))
    snap = build_snapshot(rows)
    facts, evidence, _log = extract_facts(snap, attrs)
    return snap, attrs, facts, evidence

class TestGateSemantic(unittest.TestCase):
    def test_kt01_claim_as_quantity_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Sugar Free Soda 330mL",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        claim = [f for f in facts if f["attribute_id"] == "food.sugar_claim"][0]
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.sugar_claim":
                f["normalized_value"] = "0"; f["status"] = "ASSERTED"
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertIn(claim["fact_id"], {r["fact_id"] for r in rejected})

    def test_kt03_sodium_caseinate_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Cheese Sauce",
                 "description": "", "specifications": "Ingredients: Sodium Caseinate 2g"}]
        snap, attrs, facts, ev = extract(rows)
        self.assertTrue([f for f in facts if f["attribute_id"] == "food.sodium"])
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(any(r["fact_id"] in {f["fact_id"] for f in facts if f["attribute_id"] == "food.sodium"} for r in rejected))

    def test_kt04_preparation_volume_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Sauce Mix",
                 "description": "", "specifications": "Volume: Add 200mL water and stir"}]
        snap, attrs, facts, ev = extract(rows)
        vol = [f for f in facts if f["attribute_id"] == "food.volume"]
        self.assertTrue(vol)
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertIn(vol[0]["fact_id"], {r["fact_id"] for r in rejected})

    def test_kt05_flavor_as_mass_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.net_mass":
                f["attribute_id"] = "food.flavor"
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(rejected)

    def test_kt08_unknown_subject_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        tampered[0]["subject_id"] = "P1.PH:UNKNOWN"
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertIn(tampered[0]["fact_id"], {r["fact_id"] for r in rejected})

    def test_kt09_conflicting_values_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g and 600g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        self.assertTrue(facts)
        tampered = copy.deepcopy(facts)
        dup = copy.deepcopy(tampered[0])
        dup["fact_id"] = "FA-DUP"
        dup["normalized_value"] = "700"
        tampered.append(dup)
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        rej_ids = {r["fact_id"] for r in rejected}
        self.assertIn(tampered[0]["fact_id"], rej_ids)
        self.assertIn("FA-DUP", rej_ids)

    def test_kt11_duplicate_fact_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        doubled = facts + copy.deepcopy(facts[:1])
        kept, rejected = gate_facts(doubled, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertEqual(len(kept), len(facts))
        self.assertTrue(rejected)

    def test_kt13_dimension_mismatch_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "", "specifications": "Energy 250 kcal per 100g"}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.energy":
                f["unit"] = "g"
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(any("UNIT_DIMENSION" in str(r["reasons"]) for r in rejected))

    def test_kt21_gate_is_pure_filter(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "Low fat", "specifications": "Sugar Free"}]
        snap, attrs, facts, ev = extract(rows)
        before = copy.deepcopy(facts)
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertEqual(facts, before)
        self.assertTrue({f["fact_id"] for f in kept} | {r["fact_id"] for r in rejected}
                        == {f["fact_id"] for f in facts})

    def test_kt02_coconut_not_dairy_source(self):
        rows = [{"product_id": "P1.PH", "product_name": "Coconut Milk Powder 500g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.net_mass":
                f["attribute_id"] = "food.milk_ingredient"
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(any("MILK_SOURCE" in str(r["reasons"]) for r in rejected))

if __name__ == "__main__":
    unittest.main()
