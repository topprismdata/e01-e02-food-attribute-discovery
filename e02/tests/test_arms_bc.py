import inspect, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arms_bc import ArmConfig, DemoLocalProvider, build_messages, run_arm

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

ROWS = [
    {"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
     "description": "Fresh milk drink", "specifications": "12 bags"},
]

def full_item(**kw):
    item = {"attribute_id": "food.net_mass", "subject_id": "P1.PH:PRODUCT",
            "subject_kind": "PRODUCT", "raw_value": "500g",
            "normalized_value": "500", "unit": "g",
            "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
            "product_state": "UNKNOWN", "qualifier": "EXACT",
            "assertion_kind": "SOURCE", "status": "ASSERTED",
            "derivation_ref": None,
            "value": {"type": "DECIMAL", "decimal": "500"},
            "evidence": {"source_field": "title", "quote": "500g", "occurrence": 0}}
    item.update(kw)
    return item

class FakeProvider:
    def __init__(self, fail_times=0, payload=None):
        self.calls = []
        self.fail_times = fail_times
        self.payload = payload if payload is not None else [full_item()]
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

    def test_missing_contract_field_rejected(self):
        item = full_item()
        del item["basis"]
        result = run_arm(self.snap, self.attrs, FakeProvider(payload=[item]), ArmConfig(arm="B"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["rejected"][0]["reason"], "MISSING_CONTRACT_FIELD")

    def test_wrong_field_evidence_rejected(self):
        item = full_item(evidence={"source_field": "specifications", "quote": "500g"})
        result = run_arm(self.snap, self.attrs, FakeProvider(payload=[item]), ArmConfig(arm="C"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["rejected"][0]["reason"], "UNBOUND_RAW_VALUE")

    def test_unknown_subject_rejected(self):
        item = full_item(subject_id="P1.PH:NOPE")
        result = run_arm(self.snap, self.attrs, FakeProvider(payload=[item]), ArmConfig(arm="B"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["rejected"][0]["reason"], "SUBJECT_UNKNOWN")

    def test_subject_graph_visible_to_model(self):
        provider = FakeProvider()
        run_arm(self.snap, self.attrs, provider, ArmConfig(arm="B"))
        blob = json.dumps(provider.calls[0], ensure_ascii=False)
        self.assertIn("P1.PH:PRODUCT", blob)

    def test_evidence_occurrence_binds_nth_match(self):
        rows = [{"product_id": "P1.PH", "product_name": "Milk 500g pack 500g",
                 "description": "", "specifications": ""}]
        snap = build_snapshot(rows)
        item = full_item(evidence={"source_field": "title", "quote": "500g", "occurrence": 1})
        result = run_arm(snap, self.attrs, FakeProvider(payload=[item]), ArmConfig(arm="B"))
        self.assertEqual(len(result["facts"]), 1)
        ev = result["evidence"][0]
        self.assertEqual(ev["start"], "Milk 500g pack 500g".rindex("500g"))

    def test_evidence_occurrence_out_of_range_rejected(self):
        item = full_item(evidence={"source_field": "title", "quote": "500g", "occurrence": 5})
        result = run_arm(self.snap, self.attrs, FakeProvider(payload=[item]), ArmConfig(arm="B"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["rejected"][0]["reason"], "UNBOUND_RAW_VALUE")

    def test_raw_outputs_recorded(self):
        result = run_arm(self.snap, self.attrs, FakeProvider(), ArmConfig(arm="B"))
        self.assertEqual(len(result["raw_outputs"]), 1)
        self.assertEqual(result["raw_outputs"][0]["product_id"], "P1.PH")
        self.assertIn("food.net_mass", result["raw_outputs"][0]["raw_out"])

    def test_candidate_ids_unique_per_proposition(self):
        item2 = full_item()
        item2["basis"] = {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
        result = run_arm(self.snap, self.attrs,
                         FakeProvider(payload=[full_item(), item2]), ArmConfig(arm="B"))
        self.assertEqual(len(result["facts"]), 2)
        self.assertNotEqual(result["facts"][0]["candidate_id"], result["facts"][1]["candidate_id"])
        self.assertNotEqual(result["facts"][0]["semantic_fact_key"],
                            result["facts"][1]["semantic_fact_key"])
        self.assertNotEqual(result["facts"][0]["fact_id"], result["facts"][1]["fact_id"])

    def test_missing_occurrence_with_repeated_quote_rejected(self):
        rows = [{"product_id": "P1.PH", "product_name": "Milk 500g pack 500g",
                 "description": "", "specifications": ""}]
        snap = build_snapshot(rows)
        item = full_item(evidence={"source_field": "title", "quote": "500g"})
        result = run_arm(snap, self.attrs, FakeProvider(payload=[item]), ArmConfig(arm="B"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["rejected"][0]["reason"], "UNBOUND_RAW_VALUE")

    def test_demo_provider_empty_output_is_valid(self):
        result = run_arm(self.snap, self.attrs, DemoLocalProvider(), ArmConfig(arm="C"))
        self.assertEqual(result["facts"], [])
        self.assertEqual(result["failures"], [])

if __name__ == "__main__":
    unittest.main()
