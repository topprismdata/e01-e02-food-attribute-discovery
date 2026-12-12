import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arms_bc import DemoLocalProvider
from run_arms import run_executor, verify_sealed

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

ROWS = [
    {"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
     "description": "Fresh milk", "specifications": "12 bags"},
    {"product_id": "P2.PH", "product_name": "Beta Bar",
     "description": "", "specifications": ""},
]

class TestExecutor(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot(ROWS)

    def test_all_arms_accounted_and_sealed(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = run_executor(self.snap, self.attrs, out_dir=td)
            self.assertEqual(sorted(manifest["arms"].keys()), ["A", "B", "C"])
            for arm in ("A", "B", "C"):
                self.assertEqual(manifest["arms"][arm]["outcomes"], 2, arm)
            self.assertGreater(manifest["arms"]["A"]["facts"], 0)
            self.assertTrue(verify_sealed(manifest, td))

    def test_tamper_detected(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = run_executor(self.snap, self.attrs, out_dir=td)
            with open(os.path.join(td, "arm_a_facts.jsonl"), "a", encoding="utf-8") as fh:
                fh.write("{}\n")
            self.assertFalse(verify_sealed(manifest, td))

    def test_deterministic_manifest_hashes(self):
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            m1 = run_executor(self.snap, self.attrs, out_dir=td1)
            m2 = run_executor(self.snap, self.attrs, out_dir=td2)
            self.assertEqual(m1["arms"]["A"]["facts_sha256"], m2["arms"]["A"]["facts_sha256"])
            self.assertEqual(m1["arms"]["B"]["facts_sha256"], m2["arms"]["B"]["facts_sha256"])

    def test_executor_seals_raw_outputs_and_rejections(self):
        class BadProvider:
            def __call__(self, messages):
                return '[{"attribute_id": "food.net_mass"}]'
        with tempfile.TemporaryDirectory() as td:
            manifest = run_executor(self.snap, self.attrs,
                                    providers={"B": BadProvider(), "C": DemoLocalProvider()},
                                    out_dir=td)
            self.assertEqual(manifest["arms"]["B"]["raw_outputs"], 2)
            self.assertEqual(manifest["arms"]["B"]["rejected"], 2)
            raw = open(os.path.join(td, "arm_b_raw_outputs.jsonl"), encoding="utf-8").read()
            self.assertIn("food.net_mass", raw)
            self.assertTrue(os.path.exists(os.path.join(td, "arm_b_rejected.jsonl")))
            self.assertTrue(verify_sealed(manifest, td))
            with open(os.path.join(td, "arm_b_raw_outputs.jsonl"), "a", encoding="utf-8") as fh:
                fh.write("{}\n")
            self.assertFalse(verify_sealed(manifest, td))

    def test_verify_sealed_rejects_empty_arms(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertFalse(verify_sealed({"arms": {}}, td))

    def test_verify_sealed_rejects_missing_arm(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = run_executor(self.snap, self.attrs, out_dir=td)
            partial = {"arms": {"A": manifest["arms"]["A"]}}
            self.assertFalse(verify_sealed(partial, td))

    def test_verify_sealed_rejects_count_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = run_executor(self.snap, self.attrs, out_dir=td)
            manifest["arms"]["A"]["facts"] = manifest["arms"]["A"]["facts"] + 1
            self.assertFalse(verify_sealed(manifest, td))

if __name__ == "__main__":
    unittest.main()
