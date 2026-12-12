import copy, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from gate import gate_facts, gate_tiers

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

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
        title_rec = [r for r in snap["source_records"] if r["source_field"] == "title"][0]
        start500 = title_rec["raw_text"].index("500g")
        ev2 = dict(ev[0])
        ev2["evidence_id"] = "EV-DUP"
        ev2["start"] = start500
        ev2["end"] = start500 + len("500g")
        ev2["quote"] = "500g"
        ev = list(ev) + [ev2]
        dup = copy.deepcopy(tampered[0])
        dup["fact_id"] = "FA-DUP"
        dup["normalized_value"] = "500"
        dup["value"] = {"type": "DECIMAL", "decimal": "500"}
        dup["evidence_ids"] = ["EV-DUP"]
        dup["evidence_links"] = [{"evidence_id": "EV-DUP", "relation": "SUPPORTS"}]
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

    def test_conflict_context_separated_by_basis(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "", "specifications": "Protein 3.2g per 100g, Protein 8g per serving"}]
        snap, attrs, facts, ev = extract(rows)
        prot = [f for f in facts if f["attribute_id"] == "food.protein"]
        self.assertTrue(prot)
        specs_rec = [r for r in snap["source_records"] if r["source_field"] == "specifications"][0]
        start8 = specs_rec["raw_text"].index("Protein 8g")
        ev2 = dict(ev[0])
        ev2["evidence_id"] = "EV2"
        ev2["start"] = start8
        ev2["end"] = start8 + len("Protein 8g")
        ev2["quote"] = "Protein 8g"
        ev = list(ev) + [ev2]
        other = copy.deepcopy(prot[0])
        other["fact_id"] = "FA-OTHER"
        other["normalized_value"] = "8"
        other["value"] = {"type": "DECIMAL", "decimal": "8"}
        other["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        other["evidence_ids"] = ["EV2"]
        other["evidence_links"] = [{"evidence_id": "EV2", "relation": "SUPPORTS"}]
        kept, rejected = gate_facts(facts + [other], ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        kept_ids = {f["fact_id"] for f in kept}
        self.assertIn(prot[0]["fact_id"], kept_ids)
        self.assertIn("FA-OTHER", kept_ids)

    def test_e2_numeric_support_required(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "", "specifications": "Protein 3g"}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.protein":
                f["normalized_value"] = "30"
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(any("VALUE_UNSUPPORTED" in str(r["reasons"]) for r in rejected))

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

    def test_e2_typed_decimal_cannot_bypass(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "", "specifications": "Protein 3g"}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.protein":
                f["normalized_value"] = None
                f["value"] = {"type": "DECIMAL", "decimal": "30"}
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(any("VALUE_UNSUPPORTED" in str(r["reasons"]) for r in rejected))

    def test_gate_tiers_publish_review_block(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "Sugar Free drink", "specifications": "Ingredients: milk, sugar"}]
        snap, attrs, facts, ev = extract(rows)
        ev_bad = copy.deepcopy(ev)
        sugar = [f for f in facts if f["attribute_id"] == "food.sugar_claim"][0]
        for e in ev_bad:
            if e["evidence_id"] == sugar["evidence_ids"][0]:
                e["quote"] = "tampered"
        tiers = gate_tiers(facts, ev_bad, snap["source_records"],
                           subjects=snap["subjects"], attrs=attrs)
        publish_attrs = {f["attribute_id"] for f in tiers["publish"]}
        review_attrs = {r["fact"]["attribute_id"] for r in tiers["review"]}
        self.assertIn("food.net_mass", publish_attrs)
        self.assertIn("food.ingredients", review_attrs)
        self.assertTrue(tiers["block"])

    def test_tampered_flavor_cannot_publish(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Drink",
                 "description": "Strawberry flavor drink", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        tampered = copy.deepcopy(facts)
        flavor = [f for f in tampered if f["attribute_id"] == "food.flavor"]
        self.assertTrue(flavor)
        for f in flavor:
            f["value"] = {"type": "ENUM", "canonical_id": "mango"}
        tiers = gate_tiers(tampered, ev, snap["source_records"],
                           subjects=snap["subjects"], attrs=attrs)
        self.assertNotIn("food.flavor", {f["attribute_id"] for f in tiers["publish"]})
        self.assertIn("food.flavor", {r["fact"]["attribute_id"] for r in tiers["review"]})

    def test_typed_decimal_conflict_without_normalized(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g and 600g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        base = [f for f in facts if f["attribute_id"] == "food.net_mass"][0]
        tampered = copy.deepcopy(facts)
        title_rec = [r for r in snap["source_records"] if r["source_field"] == "title"][0]
        start600 = title_rec["raw_text"].index("500g")
        ev2 = dict(ev[0]); ev2["evidence_id"] = "EV-TYPED"
        ev2["start"] = start600; ev2["end"] = start600 + len("500g"); ev2["quote"] = "500g"
        ev = list(ev) + [ev2]
        dup = copy.deepcopy(base)
        dup["fact_id"] = "FA-TYPED"
        dup["normalized_value"] = None
        dup["value"] = {"type": "DECIMAL", "decimal": "500"}
        dup["evidence_ids"] = ["EV-TYPED"]
        dup["evidence_links"] = [{"evidence_id": "EV-TYPED", "relation": "SUPPORTS"}]
        tampered.append(dup)
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        rej = {r["fact_id"]: r["reasons"] for r in rejected}
        self.assertIn("CONFLICT_VALUE", rej.get(base["fact_id"], []))
        self.assertIn("CONFLICT_VALUE", rej.get("FA-TYPED", []))

    def test_negated_flavor_cannot_publish(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Drink",
                 "description": "This product does not have a strawberry flavor",
                 "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        tiers = gate_tiers(facts, ev, snap["source_records"],
                           subjects=snap["subjects"], attrs=attrs)
        self.assertNotIn("food.flavor", {f["attribute_id"] for f in tiers["publish"]})

    def test_variant_available_flavor_goes_to_review(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Drink",
                 "description": "Mango juice, also available in strawberry",
                 "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        tiers = gate_tiers(facts, ev, snap["source_records"],
                           subjects=snap["subjects"], attrs=attrs)
        self.assertNotIn("food.flavor", {f["attribute_id"] for f in tiers["publish"]})
        self.assertIn("food.flavor", {r["fact"]["attribute_id"] for r in tiers["review"]})

    def test_carb_evidence_cannot_support_protein(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "", "specifications": "Protein 3g Carbohydrate: 3g"}]
        snap, attrs, facts, ev = extract(rows)
        prot = [f for f in facts if f["attribute_id"] == "food.protein"][0]
        spec_rec = [r for r in snap["source_records"] if r["source_field"] == "specifications"][0]
        start = spec_rec["raw_text"].index("Carbohydrate: 3g")
        ev2 = dict(ev[0]); ev2["evidence_id"] = "EV-CARB"
        ev2["start"] = start; ev2["end"] = start + len("Carbohydrate: 3g"); ev2["quote"] = "Carbohydrate: 3g"
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.protein":
                f["evidence_ids"] = ["EV-CARB"]
                f["evidence_links"] = [{"evidence_id": "EV-CARB", "relation": "SUPPORTS"}]
        kept, rejected = gate_facts(tampered, list(ev) + [ev2], snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertIn(prot["fact_id"], {r["fact_id"] for r in rejected})

    def test_negation_in_other_field_does_not_block_halal(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Drink",
                 "description": "", "specifications": "organic=[No], dietary_needs=[Halal]"}]
        snap, attrs, facts, ev = extract(rows)
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        halal_rej = [r for r in rejected if r["fact_id"] in {f["fact_id"] for f in facts
                                                             if f["attribute_id"] == "food.dietary_claim"}]
        self.assertEqual([r for r in halal_rej if "NEGATED_CLAIM" in r["reasons"]], [])

    def test_negation_far_before_brand_does_not_block(self):
        rows = [{"product_id": "P1.PH", "product_name": "LCIF No Sugar Added Drink 500g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        brand_rej = [r for r in rejected if "NEGATED_CLAIM" in r["reasons"]
                     and r["fact_id"] in {f["fact_id"] for f in facts if f["attribute_id"] == "food.brand"}]
        self.assertEqual(brand_rej, [])

    def test_conflict_rejections_carry_candidate_identity(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g and 600g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = extract(rows)
        base = [f for f in facts if f["attribute_id"] == "food.net_mass"][0]
        title_rec = [r for r in snap["source_records"] if r["source_field"] == "title"][0]
        start = title_rec["raw_text"].index("500g")
        ev2 = dict(ev[0]); ev2["evidence_id"] = "EV-ID2"
        ev2["start"] = start; ev2["end"] = start + len("500g"); ev2["quote"] = "500g"
        dup = copy.deepcopy(base)
        dup["candidate_id"] = "CAND-TEST-2"
        dup["normalized_value"] = None
        dup["value"] = {"type": "DECIMAL", "decimal": "500"}
        dup["evidence_ids"] = ["EV-ID2"]
        dup["evidence_links"] = [{"evidence_id": "EV-ID2", "relation": "SUPPORTS"}]
        kept, rejected = gate_facts(facts + [dup], list(ev) + [ev2], snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        cand_ids = {r.get("candidate_id") for r in rejected if "CONFLICT_VALUE" in r["reasons"]}
        self.assertEqual(cand_ids, {base["candidate_id"], "CAND-TEST-2"})

    def test_negation_before_measurement_does_not_block_brand(self):
        rows = [{"product_id": "P1.PH", "product_name": "Chia Pudding No Sugar Added 50g LCIF",
                 "description": "", "specifications": ""}]
        snap = build_snapshot(rows)
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        facts, ev, _log = extract_facts(snap, attrs, brand_lexicon={"LCIF"})
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        brand_ids = {f["fact_id"] for f in facts if f["value"] and f["value"].get("entity_id") == "LCIF"}
        self.assertTrue(brand_ids)
        self.assertEqual([r for r in rejected if r["fact_id"] in brand_ids
                          and "NEGATED_CLAIM" in r["reasons"]], [])

if __name__ == "__main__":
    unittest.main()
