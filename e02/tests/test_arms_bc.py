import inspect, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arms_bc import ArmConfig, DemoLocalProvider, build_messages, run_arm

REFN = r"D:/projects/e01/reference_normative.jsonl"
FREEZE = r"D:/projects/e01/reference_normative_freeze.json"

ROWS = [
    {"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
     "description": "Fresh milk drink", "specifications": "12 bags"},
]

class FakeProvider:
    def __init__(self, fail_times=0, payload=None):
        self.calls = []
        self.fail_times = fail_times
        self.payload = payload if payload is not None else [
            {"attribute_id": "food.net_mass", "raw_value": "500g"}]
    def __call__(self, messages):
        self.calls.append(messages)
        if len(self.calls) > self.fail_times:
            return json.dumps(self.payload)
        raise RuntimeError("provider unavailable")

class TestArmsBC(unittest.TestCase):
    def setUp(self):
        self.attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot(ROWS)

    def test_fact_bound_to_evidence(self):
        result = run_arm(self.snap, self.attrs, FakeProvider(), ArmConfig(arm="B"))
        self.assertEqual(result["failures"], [])
        self.assertEqual(len(result["facts"]), 1)
        fact = result["facts"][0]
        self.assertEqual(fact["normalized_value"], "500")
        self.assertEqual(fact["status"], "ASSERTED")

    def test_budget_blocks_without_truncation(self):
        provider = FakeProvider()
        cfg = ArmConfig(arm="C", max_input_chars=10)
        result = run_arm(self.snap, self.attrs, provider, cfg)
        self.assertEqual(provider.calls, [])
        self.assertEqual(result["failures"][0]["reason"], "BUDGET_EXCEEDED")

    def test_retry_then_success(self):
        provider = FakeProvider(fail_times=2)
        cfg = ArmConfig(arm="B", max_retries=2)
        result = run_arm(self.snap, self.attrs, provider, cfg)
        self.assertEqual(len(result["facts"]), 1)
        self.assertGreaterEqual(result["log"]["retries"], 2)

    def test_retry_exhausted_records_failure(self):
        provider = FakeProvider(fail_times=99)
        cfg = ArmConfig(arm="B", max_retries=1)
        result = run_arm(self.snap, self.attrs, provider, cfg)
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["failures"][0]["attempts"], 2)

    def test_full_view_larger_than_minimal(self):
        texts = {"title": "Milk", "description": "d", "specifications": "s"}
        minimal = build_messages(texts, self.attrs, "minimal")
        full = build_messages(texts, self.attrs, "full")
        self.assertGreater(len(json.dumps(full)), len(json.dumps(minimal)))

    def test_no_ref_parameter(self):
        params = list(inspect.signature(run_arm).parameters)
        self.assertFalse(any("ref" in p for p in params))

    def test_demo_provider_empty_output_is_valid(self):
        result = run_arm(self.snap, self.attrs, DemoLocalProvider(), ArmConfig(arm="C"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["failures"], [])

if __name__ == "__main__":
    unittest.main()
