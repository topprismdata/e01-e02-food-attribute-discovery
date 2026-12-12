"""E02-CORE freeze gate: six cross-module invariants (G1-G6), end-to-end scenarios."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from arms_bc import run_arm, ArmConfig, DemoLocalProvider
from gate import gate_facts, gate_tiers
from evaluate import evaluate_facts
from evolution import create_proposal, approve_proposal, apply_proposal, rollback_proposal, attrs_sha256
from impact import analyze_impact, build_channel_view, oracle_scored, migrate_facts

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


class TestCoreInvariants(unittest.TestCase):
    def test_g1_identity_conserved_through_gate(self):
        attrs = _attrs()
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": ""}]
        snap = build_snapshot(rows)
        import json as _json
        _item = {"attribute_id": "food.net_mass", "subject_id": "P1.PH:PRODUCT",
                 "subject_kind": "PRODUCT", "raw_value": "500g", "normalized_value": "500",
                 "unit": "g", "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
                 "product_state": "UNKNOWN", "qualifier": "EXACT", "assertion_kind": "SOURCE",
                 "status": "ASSERTED", "derivation_ref": None,
                 "value": {"type": "DECIMAL", "decimal": "500"},
                 "evidence": {"source_field": "title", "quote": "500g", "occurrence": 0}}
        result = run_arm(snap, attrs, lambda messages: _json.dumps([_item]), ArmConfig(arm="B"))
        self.assertEqual(len(result["facts"]), 1)
        item = result["facts"][0]
        item2 = copy.deepcopy(item)
        item2["candidate_id"] = "CAND-SECOND"
        item2["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        item2["fact_id"] = item["fact_id"] + "-SECOND"
        tiers = gate_tiers([item, item2], result["evidence"], snap["source_records"],
                           subjects=snap["subjects"], attrs=attrs)
        published = {f["candidate_id"] for f in tiers["publish"]}
        # identity: distinct candidates never merge; support: PER_SERVING has no serving
        # evidence in the title, so it must route to REVIEW, not PUBLISH (R6-03).
        self.assertEqual(published, {item["candidate_id"]})
        self.assertIn("CAND-SECOND", {r["fact"]["candidate_id"] for r in tiers["review"]})
        self.assertNotEqual(item["candidate_id"], item2["candidate_id"])

    def test_g2_typed_and_legacy_representations_agree(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "", "specifications": "Protein 3.2g per 100g"}]
        snap, attrs, facts, ev = _extract(rows)
        prot = [f for f in facts if f["attribute_id"] == "food.protein"][0]
        legacy = copy.deepcopy(prot)
        legacy["value"] = None
        gold = [{"product_id": "P1.PH", "attribute_id": "food.protein",
                 "normalized_value": "3.2", "unit": "g", "source_span": "3.2g"}]
        m_typed = evaluate_facts([prot], gold, attrs)
        m_legacy = evaluate_facts([legacy], gold, attrs)
        self.assertEqual(m_typed["tp"], m_legacy["tp"])
        kept_t, _r1 = gate_facts([prot], ev, snap["source_records"], subjects=snap["subjects"], attrs=attrs)
        kept_l, _r2 = gate_facts([legacy], ev, snap["source_records"], subjects=snap["subjects"], attrs=attrs)
        self.assertEqual(len(kept_t), len(kept_l))

    def test_g3_evidence_scope_structured_fields(self):
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Drink",
                 "description": "This product does not have a strawberry flavor",
                 "specifications": "organic=[No], dietary_needs=[Halal]"}]
        snap, attrs, facts, ev = _extract(rows)
        kept, rejected = gate_facts(facts, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        rej_ids = {r["fact_id"] for r in rejected if "NEGATED_CLAIM" in r["reasons"]}
        flavor_ids = {f["fact_id"] for f in facts if f["attribute_id"] == "food.flavor"}
        halal_ids = {f["fact_id"] for f in facts if f["attribute_id"] == "food.dietary_claim"}
        self.assertTrue(flavor_ids & rej_ids)
        self.assertFalse(halal_ids & rej_ids)

    def test_g4_authorization_chain(self):
        attrs = _attrs()
        sha = attrs_sha256(attrs)
        prop = create_proposal("PE2E", "MODIFY_ATTRIBUTE",
                               payload={"attribute_id": "food.net_mass",
                                        "changes": {"definition": "revised"},
                                        "new_version": "v2"},
                               based_on_sha=sha, proposer="alice", risk_level="L1")
        approved = approve_proposal(prop, "bob", sha)["proposal"]
        tampered = copy.deepcopy(approved)
        tampered["payload"]["changes"]["definition"] = "evil"
        self.assertFalse(apply_proposal(attrs, tampered, sha)["ok"])
        applied = apply_proposal(attrs, approved, sha)
        self.assertTrue(applied["ok"], applied)
        rolled = rollback_proposal(applied["proposal"], "carol", current_attrs=applied["attrs"])
        self.assertTrue(rolled["ok"], rolled)
        self.assertEqual(attrs_sha256(rolled["attrs"]), sha)

    def test_g5_g6_migration_reaches_channel(self):
        attrs = _attrs()
        before = copy.deepcopy(attrs)
        after = copy.deepcopy(attrs)
        after["food.net_mass"]["canonical_unit"] = "kg"
        after["food.net_mass"]["version"] = "v2"
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": None, "unit": "g",
                         "value": {"type": "DECIMAL", "decimal": "500"}, "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        migrated, verified = migrate_facts(facts, before, after)
        full_view = build_channel_view(oracle_scored(after, facts),
                                       {"P1": [dict(facts["P1"][0], normalized_value="0.5", unit="kg")]})
        self.assertTrue(verified)
        self.assertEqual(report["channel_after"], full_view)
        self.assertEqual(report["channel_after"]["P1"]["food.net_mass"], "0.5")


if __name__ == "__main__":
    unittest.main()
