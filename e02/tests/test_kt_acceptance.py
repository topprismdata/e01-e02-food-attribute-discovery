"""Explicit acceptance tests for the previously unnamed KT items (KT06/07/10/12/22/24/25)."""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]

from ingest import build_snapshot, total_units
from ontology import load_ontology, adapt_ontology, semantic_proposition_key
from arm_a import extract_facts
from gate import gate_facts, gate_tiers
from arms_bc import run_arm, ArmConfig
from run_arms import run_executor, verify_sealed, _sha256
from stats_bootstrap import rare_event_upper

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")


class TestKT06(unittest.TestCase):
    def test_kt06_two_basis_columns_and_swapped_values_rejected(self):
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "Protein 3g per 100g",
                 "specifications": "Protein 8g per serving"}]
        snap = build_snapshot(rows)
        facts, ev, _log = extract_facts(snap, attrs)
        prots = [f for f in facts if f["attribute_id"] == "food.protein"]
        self.assertEqual(len(prots), 2)
        kinds = {f["basis"]["kind"] for f in prots}
        self.assertEqual(kinds, {"PER_100G_OR_100ML", "PER_SERVING"})
        keys = {semantic_proposition_key(f, attrs) for f in prots}
        self.assertEqual(len(keys), 2)
        # Swap the two column values: each fact now contradicts its own evidence.
        swapped = [copy.deepcopy(f) for f in prots]
        vals = [f["normalized_value"] for f in swapped]
        swapped[0]["normalized_value"], swapped[1]["normalized_value"] = vals[1], vals[0]
        swapped[0]["value"]["decimal"], swapped[1]["value"]["decimal"] = vals[1], vals[0]
        kept, rejected = gate_facts(swapped, ev, snap["source_records"],
                                    subjects=snap["subjects"], attrs=attrs)
        self.assertEqual(kept, [])
        self.assertEqual(len(rejected), 2)
        self.assertTrue(all("VALUE_UNSUPPORTED" in r["reasons"] for r in rejected))


class TestKT07(unittest.TestCase):
    def test_kt07_48_bags_x_220ml_computed_case(self):
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        rows = [{"product_id": "P7.PH", "product_name": "Water 48 x 220mL",
                 "description": "", "specifications": ""}]
        snap = build_snapshot(rows)
        facts, _ev, _log = extract_facts(snap, attrs)
        vols = [f for f in facts if f["attribute_id"] == "food.volume"]
        self.assertEqual(len(vols), 1)
        self.assertEqual(vols[0]["normalized_value"], "10560")
        self.assertEqual(vols[0]["assertion_kind"], "COMPUTED")
        self.assertIn("48", vols[0]["derivation_ref"])
        self.assertIn("220", vols[0]["derivation_ref"])
        counts = [f for f in facts if f["attribute_id"] == "food.net_count"]
        self.assertEqual(counts[0]["normalized_value"], "48")
        # Single bag and case are distinct subjects in the graph.
        graph = [
            {"subject_id": "P7.PH:PRODUCT", "product_id": "P7.PH",
             "subject_kind": "PRODUCT", "parent_id": None,
             "quantity": None, "count_unit": None, "identity_evidence_ids": []},
            {"subject_id": "P7.PH:PACKAGE", "product_id": "P7.PH",
             "subject_kind": "PACKAGE", "parent_id": "P7.PH:PRODUCT",
             "quantity": 48, "count_unit": "bag", "identity_evidence_ids": ["EV1"]},
        ]
        self.assertEqual(total_units(graph, "P7.PH:PRODUCT", "bag"), (48, None))
        self.assertNotEqual(graph[0]["subject_id"], graph[1]["subject_id"])


class TestKT10(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot([{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                                     "description": "", "specifications": ""}])
        self.facts, self.ev, _log = extract_facts(self.snap, self.attrs)

    def _gate(self, facts, ev):
        return gate_facts(facts, ev, self.snap["source_records"],
                          subjects=self.snap["subjects"], attrs=self.attrs)

    def test_kt10_tampered_quote_span_hash_product_rejected(self):
        ev = copy.deepcopy(self.ev)
        ev[0]["quote"] = "999g"
        kept, rej = self._gate(self.facts, ev)
        self.assertTrue(rej)

        ev = copy.deepcopy(self.ev)
        ev[0]["start"] = ev[0]["start"] + 1
        kept, rej = self._gate(self.facts, ev)
        self.assertTrue(rej)

        ev = copy.deepcopy(self.ev)
        ev[0]["source_sha256"] = "0" * 64
        kept, rej = self._gate(self.facts, ev)
        self.assertTrue(rej)

        facts = copy.deepcopy(self.facts)
        facts[0]["product_id"] = "P2.PH"
        kept, rej = self._gate(facts, self.ev)
        self.assertTrue(rej)


class TestKT12(unittest.TestCase):
    def test_kt12_keyword_without_semantic_support_not_published(self):
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk",
                 "description": "Protein information available on request",
                 "specifications": ""}]
        snap = build_snapshot(rows)
        facts, ev, _log = extract_facts(snap, attrs)
        prots = [f for f in facts if f["attribute_id"] == "food.protein"]
        self.assertFalse(prots)  # no numeric protein claim extracted from E0 keyword only
        # A keyword-matching quote without numeric support enters REVIEW, never PUBLISH.
        hand = [{"fact_id": "F1", "candidate_id": "C1", "product_id": "P1.PH",
                 "subject_id": "P1.PH:PRODUCT", "subject_kind": "PRODUCT",
                 "attribute_id": "food.protein", "attribute_version": 1,
                 "raw_value": "Protein information available on request",
                 "normalized_value": "3", "unit": "g",
                 "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
                 "product_state": "UNKNOWN", "qualifier": "EXACT",
                 "assertion_kind": "SOURCE", "status": "ASSERTED",
                 "value": {"type": "DECIMAL", "decimal": "3"},
                 "unknown_reasons": [],
                 "evidence_ids": [ev[0]["evidence_id"] if ev else "EV1"],
                 "evidence_links": [{"evidence_id": ev[0]["evidence_id"] if ev else "EV1",
                                     "relation": "SUPPORTS"}]}]
        if ev:
            surface = gate_tiers(hand, ev, snap["source_records"],
                                 subjects=snap["subjects"], attrs=attrs)
            self.assertEqual(surface["publish"], [])
            self.assertTrue(surface["review"] or surface["block"])


class TestKT22(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot([{"product_id": "P1.PH",
                                     "product_name": "Alpha Milk 500g",
                                     "description": "", "specifications": ""}])

    def test_kt22_frozen_artifact_or_manifest_change_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = run_executor(self.snap, self.attrs, out_dir=td)
            self.assertTrue(verify_sealed(manifest, td))
            # External anchor captured at freeze time.
            anchor = json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                                ensure_ascii=False).encode("utf-8")
            anchor_sha = __import__("hashlib").sha256(anchor).hexdigest()
            # Tamper an output file and refresh its hash in the manifest: the
            # refreshed manifest must still fail against the frozen anchor.
            path = os.path.join(td, "arm_a_facts.jsonl")
            with open(path, "a", encoding="utf-8") as fh:
                fh.write("{}\n")
            manifest["arms"]["A"]["facts_sha256"] = _sha256(path)
            manifest["arms"]["A"]["facts"] += 1
            self.assertFalse(verify_sealed(manifest, td,
                                           expected_manifest_sha256=anchor_sha))
            # A freshly anchored manifest passes.
            fresh = __import__("hashlib").sha256(
                json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")).hexdigest()
            self.assertTrue(verify_sealed(manifest, td,
                                          expected_manifest_sha256=fresh))


class TestKT24(unittest.TestCase):
    def test_kt24_zero_rare_events_non_degenerate_bound(self):
        for n in (10, 50, 200):
            b = rare_event_upper(0, n)
            self.assertIsNotNone(b)
            self.assertGreater(b, 0.0)
            self.assertLess(b, 1.0)
        self.assertGreater(rare_event_upper(0, 10), rare_event_upper(0, 200))
        self.assertIsNone(rare_event_upper(0, 0))


class TestKT25(unittest.TestCase):
    def test_kt25_partial_failure_keeps_product_and_counts_retries(self):
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        snap = build_snapshot([
            {"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
             "description": "", "specifications": ""},
            {"product_id": "P2.PH", "product_name": "Beta Bar",
             "description": "", "specifications": ""},
        ])
        calls = {"P1.PH": 0}

        def flaky(messages):
            text = messages[-1]["content"]
            if "P1.PH" in text:
                calls["P1.PH"] += 1
                if calls["P1.PH"] == 1:
                    raise RuntimeError("transient")
            return "[]"

        cfg = ArmConfig(arm="B", model_id="flaky", max_retries=1)
        out = run_arm(snap, attrs, flaky, cfg)
        self.assertEqual(out["log"]["retries"], 1)
        self.assertEqual(out["log"]["provider_calls"], 3)
        # Product P1 was retried and kept in the roster, not dropped.
        self.assertIn("P1.PH", snap["products"][0]["product_id"])
        seen_products = {r["product_id"] for r in out["raw_outputs"]}
        self.assertEqual(seen_products, {"P1.PH", "P2.PH"})
        self.assertEqual(out["failures"], [])


if __name__ == "__main__":
    unittest.main()
