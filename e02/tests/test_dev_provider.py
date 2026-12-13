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


if __name__ == "__main__":
    unittest.main()
