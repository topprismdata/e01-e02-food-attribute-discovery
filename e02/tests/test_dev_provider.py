import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from arms_bc import LocalCompatProvider
from dev_run import run_dev

ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]


class _FakeTransport:
    def __call__(self, url, payload, timeout):
        return {"choices": [{"message": {"content": _payload_for(payload)}}]}


def _payload_for(payload):
    msgs = json.dumps(payload.get("messages", []), ensure_ascii=False)
    if "food.net_mass" in msgs and "500g" in msgs:
        item = {"attribute_id": "food.net_mass", "subject_id": "P1.PH:PRODUCT",
                "subject_kind": "PRODUCT", "raw_value": "500g", "normalized_value": "500",
                "unit": "g", "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
                "product_state": "UNKNOWN", "qualifier": "EXACT", "assertion_kind": "SOURCE",
                "status": "ASSERTED", "derivation_ref": None,
                "value": {"type": "DECIMAL", "decimal": "500"},
                "evidence": {"source_field": "title", "quote": "500g", "occurrence": 0}}
        return json.dumps([item])
    return "[]"


class TestDevProvider(unittest.TestCase):
    def test_nonlocal_endpoint_refused(self):
        with self.assertRaises(ValueError):
            LocalCompatProvider(base_url="https://api.example.com/v1")

    def test_local_provider_roundtrip_via_fake_transport(self):
        provider = LocalCompatProvider(transport=_FakeTransport())
        out = provider([{"role": "user", "content": "food.net_mass 500g"}])
        self.assertIn("food.net_mass", out)

    def test_run_dev_seals_bcd_with_fake_model(self):
        provider = LocalCompatProvider(transport=_FakeTransport())
        with tempfile.TemporaryDirectory() as td:
            report = run_dev(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                             td, provider, model_label="fake-local", limit=1)
            self.assertEqual(report["label"], "DEV_NOT_FORMAL")
            self.assertTrue(report["sealed_ok"])
            self.assertTrue(os.path.exists(os.path.join(td, "arm_d_manifest.json")))
            self.assertTrue(os.path.exists(os.path.join(td, "arm_d_facts.jsonl")))
            self.assertEqual(report["ref_f_status"], "NOT_AVAILABLE")
            self.assertIsNone(report["scores_ref_f_formal"])
            self.assertEqual(report["family_clusters"]["n_products"], 1)
            self.assertEqual(report["family_clusters"]["n_families"], 1)
            self.assertIn("C_minus_B", report["stats_diagnostic_ref_o"])
            self.assertIn("D_minus_C", report["stats_diagnostic_ref_o"])

    def test_run_dev_ref_f_requires_structured_gold(self):
        provider = LocalCompatProvider(transport=_FakeTransport())
        with tempfile.TemporaryDirectory() as td:
            bad = os.path.join(td, "ref_o_gold.jsonl")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"product_id": "1360999954.VN",
                                     "attribute_id": "food.net_mass",
                                     "source_span": "500g",
                                     "normalized_value": "500"}) + "\n")
            with self.assertRaises(ValueError):
                run_dev(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                        os.path.join(td, "out"), provider, limit=1,
                        ref_f_gold_path=bad)

    def test_run_dev_ref_f_scores_structured_gold(self):
        provider = LocalCompatProvider(transport=_FakeTransport())
        with tempfile.TemporaryDirectory() as td:
            good = os.path.join(td, "ref_f_gold.jsonl")
            with open(good, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "product_id": "1360999954.VN",
                    "subject_id": "1360999954.VN:PRODUCT",
                    "attribute_id": "food.net_mass",
                    "normalized_value": "500", "unit": "g",
                    "basis": {"kind": "PER_PACKAGE", "quantity": "1",
                              "unit": "package"},
                    "qualifier": "EXACT", "assertion_kind": "SOURCE",
                    "attribute_version": "v1", "source_span": "500g"
                }) + "\n")
            report = run_dev(str(ROOT / "e02" / "reports" / "snapshot_cohort80"),
                             os.path.join(td, "out"), provider, limit=1,
                             ref_f_gold_path=good)
            self.assertEqual(report["ref_f_status"], "SCORED")
            self.assertEqual(report["scores_ref_f_formal"]["B"]["gold_pairs"], 1)
            self.assertEqual(report["scores_ref_f_formal"]["D"]["gold_pairs"], 1)


if __name__ == "__main__":
    unittest.main()
