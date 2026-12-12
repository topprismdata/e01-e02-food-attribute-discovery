import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from demo import score_facts

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

class TestDemoScoring(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        rows = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
                 "description": "Low fat milk drink",
                 "specifications": "Energy 250 kcal per 100g, Protein 3.2g"}]
        self.facts, _ev, _log = extract_facts(build_snapshot(rows), self.attrs)

    def test_score_precision_recall(self):
        ref = [
            {"product_id": "P1.PH", "attribute_id": "food.net_mass"},
            {"product_id": "P1.PH", "attribute_id": "food.energy"},
            {"product_id": "P1.PH", "attribute_id": "food.sodium"},
        ]
        m = score_facts(self.facts, ref)
        # predicted pairs (scored): net_mass, energy, protein, fat_claim
        self.assertEqual(m["tp"], 2)
        self.assertEqual(m["gold_pairs"], 3)
        self.assertAlmostEqual(m["recall"], 2 / 3)
        self.assertAlmostEqual(m["precision"], 2 / 4)

    def test_structural_parent_not_scored(self):
        ref = [{"product_id": "P1.PH", "attribute_id": "food.net_content"}]
        m = score_facts(self.facts, ref)
        self.assertEqual(m["gold_pairs"], 0)

    def test_value_level_scoring(self):
        ref = [
            {"product_id": "P1.PH", "attribute_id": "food.net_mass", "source_span": "500g"},
            {"product_id": "P1.PH", "attribute_id": "food.energy", "source_span": "999 kcal"},
            {"product_id": "P1.PH", "attribute_id": "food.sodium", "source_span": "5mg"},
        ]
        m = score_facts(self.facts, ref)
        self.assertEqual(m["tp"], 2)
        self.assertEqual(m["value_tp"], 1)
        self.assertAlmostEqual(m["value_precision"], 1 / 4)
        self.assertAlmostEqual(m["value_recall"], 1 / 3)

    def test_html_report_generated(self):
        import tempfile
        from demo import run_demo
        with tempfile.TemporaryDirectory() as td:
            run_demo(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                     str(ROOT / "e01" / "reference_observable_evidence_final.jsonl"), td)
            page = open(os.path.join(td, "index.html"), encoding="utf-8").read()
            self.assertIn("DEV_NOT_FORMAL", page)
            import json as _j
            snap_id = _j.load(open(str(ROOT / "e02" / "reports" / "snapshot_cohort80" / "snapshot_manifest.json"),
                                   encoding="utf-8"))["snapshot_id"]
            self.assertIn(snap_id[:8], page)

    def test_run_manifest_hashes_outputs(self):
        import hashlib, json, tempfile
        from demo import run_demo
        with tempfile.TemporaryDirectory() as td:
            run_demo(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                     str(ROOT / "e01" / "reference_observable_evidence_final.jsonl"), td)
            man = json.load(open(os.path.join(td, "run_manifest.json"), encoding="utf-8"))
            self.assertEqual(man["demo_status"], "DEV_NOT_FORMAL")
            facts_path = os.path.join(td, "facts.jsonl")
            expect = hashlib.sha256(open(facts_path, "rb").read()).hexdigest()
            self.assertEqual(man["outputs_sha256"]["facts.jsonl"], expect)
            import glob as _glob
            src_files = {os.path.basename(p) for p in _glob.glob(os.path.join(
                os.path.dirname(__file__), "..", "src", "*.py"))}
            self.assertEqual(set(man["code_sha256"].keys()), src_files)

    def test_brand_lexicon_sha_recorded(self):
        import hashlib, json, tempfile
        from demo import run_demo
        with tempfile.TemporaryDirectory() as td:
            run_demo(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                     str(ROOT / "e01" / "reference_observable_evidence_final.jsonl"), td)
            metrics = json.load(open(os.path.join(td, "metrics.json"), encoding="utf-8"))
            kg = ROOT / "AutoPKG" / "data" / "lazada_autopkg_kg_nodes.csv"
            if kg.exists():
                expect = hashlib.sha256(kg.read_bytes()).hexdigest()
                self.assertFalse(metrics["brand_lexicon_missing"])
            else:
                expect = None
                self.assertTrue(metrics["brand_lexicon_missing"])
            self.assertEqual(metrics["brand_lexicon_sha256"], expect)

    def test_demo_includes_executor_sealing(self):
        import tempfile
        from demo import run_demo
        from run_arms import verify_sealed
        import json as _json
        with tempfile.TemporaryDirectory() as td:
            run_demo(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                     str(ROOT / "e01" / "reference_observable_evidence_final.jsonl"), td)
            ex_dir = os.path.join(td, "executor")
            man = _json.load(open(os.path.join(ex_dir, "run_manifest.json"), encoding="utf-8"))
            self.assertTrue(verify_sealed(man, ex_dir))
            self.assertEqual(man["arms"]["A"]["outcomes"], 80)

if __name__ == "__main__":
    unittest.main()
