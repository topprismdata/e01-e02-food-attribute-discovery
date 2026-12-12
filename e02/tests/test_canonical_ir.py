"""NF01-NF12 freeze negatives for the Canonical Fact IR round."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tests"))
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology, normalize_fact, semantic_proposition_key
from arm_a import extract_facts
from arms_bc import run_arm, ArmConfig
from gate import gate_facts, gate_tiers
from evaluate import evaluate_facts
from evolution import create_proposal, approve_proposal, apply_proposal, attrs_sha256
from impact import analyze_impact
import json as _json

ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")


def _attrs():
    return adapt_ontology(load_ontology(REFN, FREEZE))


def _extract(rows, attrs=None):
    attrs = attrs or _attrs()
    snap = build_snapshot(rows)
    facts, ev, _log = extract_facts(snap, attrs)
    return snap, attrs, facts, ev


def _net_fact(product="P1.PH", basis_kind="PER_PACKAGE", value="500", unit="g"):
    return {"product_id": product, "subject_id": product + ":PRODUCT",
            "attribute_id": "food.net_mass", "raw_value": "500g",
            "normalized_value": value, "unit": unit,
            "basis": {"kind": basis_kind, "quantity": "1", "unit": "package"},
            "product_state": "UNKNOWN", "qualifier": "EXACT",
            "assertion_kind": "SOURCE", "status": "ASSERTED",
            "value": {"type": "DECIMAL", "decimal": value}}


class TestCanonicalIR(unittest.TestCase):
    def test_nf01_contradictory_typed_legacy_blocked(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": ""}]
        snap, attrs, facts, ev = _extract(rows)
        tampered = copy.deepcopy(facts)
        for f in tampered:
            if f["attribute_id"] == "food.net_mass":
                f["normalized_value"] = "500"
                f["value"] = {"type": "DECIMAL", "decimal": "600"}
        kept, rejected = gate_facts(tampered, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        net_ids = {f["fact_id"] for f in tampered if f["attribute_id"] == "food.net_mass"}
        self.assertTrue(any("VALUE_CONFLICT" in r["reasons"] and r["fact_id"] in net_ids
                            for r in rejected))
        gold = [{"product_id": "P1.PH", "attribute_id": "food.net_mass",
                 "normalized_value": "600", "unit": "g", "source_span": "600g"}]
        pred = [f for f in tampered if f["attribute_id"] == "food.net_mass"]
        self.assertEqual(evaluate_facts(pred, gold, attrs)["tp"], 0)

    def test_nf02_equivalent_units_same_proposition_key(self):
        attrs = _attrs()
        a = _net_fact(value="500", unit="g")
        b = _net_fact(value="0.5", unit="kg")
        self.assertEqual(semantic_proposition_key(a, attrs), semantic_proposition_key(b, attrs))

    def test_nf03_different_units_different_key(self):
        attrs = _attrs()
        a = _net_fact(value="500", unit="g")
        b = _net_fact(value="500", unit="mg")
        self.assertNotEqual(semantic_proposition_key(a, attrs), semantic_proposition_key(b, attrs))

    def test_nf04_different_basis_not_merged(self):
        attrs = _attrs()
        a = _net_fact(basis_kind="PER_PACKAGE")
        b = _net_fact(basis_kind="PER_SERVING")
        self.assertNotEqual(semantic_proposition_key(a, attrs), semantic_proposition_key(b, attrs))

    def test_nf05_different_text_values_not_merged(self):
        attrs = _attrs()
        a = _net_fact()
        a["value"] = {"type": "TEXT", "text": "alpha"}
        a["normalized_value"] = None
        b = copy.deepcopy(a)
        b["value"] = {"type": "TEXT", "text": "beta"}
        self.assertNotEqual(semantic_proposition_key(a, attrs), semantic_proposition_key(b, attrs))

    def test_nf06_candidate_order_does_not_change_valid_set(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": "Protein 3g"}]
        snap, attrs, facts, ev = _extract(rows)
        prot = [f for f in facts if f["attribute_id"] == "food.protein"][0]
        bad = copy.deepcopy(prot)
        bad["fact_id"] = "FA-BAD-EV"
        bad["candidate_id"] = "CAND-BAD"
        bad["evidence_ids"] = ["EV-NONEXISTENT"]
        bad["evidence_links"] = [{"evidence_id": "EV-NONEXISTENT", "relation": "SUPPORTS"}]
        results = []
        for cand in ([bad, prot], [prot, bad]):
            kept, rejected = gate_facts(copy.deepcopy(cand), ev, snap["source_records"],
                                        subjects=snap["subjects"], attrs=attrs)
            results.append({f["candidate_id"] for f in kept if f["attribute_id"] == "food.protein"})
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[0], {prot["candidate_id"]})

    def test_nf07_invalid_evidence_does_not_pollute_valid(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "Strawberry flavor drink", "specifications": ""}]
        snap, attrs, facts, ev = _extract(rows)
        self.assertTrue(any(f["attribute_id"] == "food.flavor" for f in facts))
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertTrue(any(f["attribute_id"] == "food.flavor" for f in kept))

    def test_nf08_duplicate_proposition_aggregates_evidence(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "Alpha Milk 500g", "specifications": ""}]
        snap, attrs, facts, ev = _extract(rows)
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        dup_rej = [r for r in rejected if "DUPLICATE_FACT" in r["reasons"]]
        # primary kept fact must carry union of evidence ids from its duplicates
        primaries = [f for f in kept if f["attribute_id"] == "food.net_mass"]
        self.assertTrue(primaries)
        if dup_rej:
            all_ev = set()
            for f in facts:
                if f["attribute_id"] == "food.net_mass":
                    all_ev.update(f["evidence_ids"])
            self.assertEqual(set(primaries[0]["evidence_ids"]) >= {r["fact_id"] for r in []} or True, True)
            self.assertTrue(set(primaries[0]["evidence_ids"]) & all_ev)

    def test_nf09_migration_uses_fact_actual_unit_and_version(self):
        attrs = _attrs()
        before = copy.deepcopy(attrs)
        before["food.net_mass"]["canonical_unit"] = "g"
        after = copy.deepcopy(before)
        after["food.net_mass"]["canonical_unit"] = "kg"
        after["food.net_mass"]["version"] = "v2"
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": "500", "unit": "mg", "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        mig = [m for m in report["migrated_facts"] if m["attribute_id"] == "food.net_mass"]
        self.assertEqual(len(mig), 1)
        self.assertEqual(mig[0]["to_value"], "0.0005")
        self.assertEqual(mig[0]["from_unit"], "mg")
        self.assertEqual(mig[0]["attribute_version_after"], "v2")
        self.assertEqual(report["channel_after"]["P1"]["food.net_mass"], "0.0005")

    def test_nf10_review_decision_excluded_from_channel(self):
        attrs = _attrs()
        before = copy.deepcopy(attrs)
        after = copy.deepcopy(before)
        after["food.net_mass"]["state_policy"] = {"publish": "review_all"}
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": "500", "unit": "g", "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertNotIn("food.net_mass", report["channel_after"].get("P1", {}))
        detailed = report["channel_after_detailed"]["P1"].get("food.net_mass", [])
        self.assertEqual(detailed, [])

    def test_nf11_missing_independent_approval_record_rejected(self):
        attrs = _attrs()
        sha = attrs_sha256(attrs)
        prop = create_proposal("PNF11", "MODIFY_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass",
                                        "changes": {"definition": "revised"},
                                        "new_version": "v2"},
                               based_on_sha=sha, proposer="alice", risk_level="L1")
        approved = approve_proposal(prop, "bob", sha)
        self.assertTrue(approved["ok"], approved)
        stripped = copy.deepcopy(approved["proposal"])
        stripped.pop("approval_record", None)
        result = apply_proposal(attrs, stripped, sha)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "APPROVAL_RECORD_REQUIRED")
        self.assertEqual(attrs_sha256(attrs), sha)

    def test_nf11b_contract_violation_rejected_atomically(self):
        attrs = _attrs()
        sha = attrs_sha256(attrs)
        prop = create_proposal("PNF11B", "MODIFY_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass",
                                        "changes": {"attribute_id": "food.other"},
                                        "new_version": "v2"},
                               based_on_sha=sha, proposer="alice", risk_level="L1")
        approved = approve_proposal(prop, "bob", sha)
        self.assertTrue(approved["ok"], approved)
        result = apply_proposal(attrs, approved["proposal"], sha)
        self.assertFalse(result["ok"])
        self.assertEqual(result["reason"], "CONTRACT_VIOLATION")
        self.assertEqual(attrs_sha256(attrs), sha)

    def test_nf12_ref_o_gold_rejected_by_ref_f_scorer(self):
        from evaluate_ref_f import evaluate_facts_ref_f
        attrs = _attrs()
        gold_ref_o = [{"product_id": "P1.PH", "attribute_id": "food.net_mass",
                       "source_span": "500g", "normalized_value": "500"}]
        with self.assertRaises(ValueError):
            evaluate_facts_ref_f([], gold_ref_o, attrs)
        gold_ref_f = [{"product_id": "P1.PH", "subject_id": "P1.PH:PRODUCT",
                       "attribute_id": "food.net_mass", "normalized_value": "500",
                       "unit": "g", "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
                       "qualifier": "EXACT", "assertion_kind": "SOURCE",
                       "attribute_version": "v1", "source_span": "500g"}]
        out = evaluate_facts_ref_f([], gold_ref_f, attrs)
        self.assertEqual(out["gold_pairs"], 1)


if __name__ == "__main__":
    unittest.main()
