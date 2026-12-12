import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
from ingest import build_snapshot
from ontology import load_ontology, adapt_ontology
from arm_a import extract_facts
from gate import gate_facts

REFN = str(ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(ROOT / "e01" / "reference_normative_freeze.json")

ROWS = [{"product_id": "P1.PH", "product_name": "Alpha Milk 500g",
         "description": "Low fat milk drink",
         "specifications": "Energy 250 kcal per 100g"}]

class TestGate(unittest.TestCase):
    def setUp(self):
        attrs = adapt_ontology(load_ontology(REFN, FREEZE))
        self.snap = build_snapshot(ROWS)
        self.facts, self.evidence, _log = extract_facts(self.snap, attrs)

    def test_all_extracted_pass_gate(self):
        kept, rejected = gate_facts(self.facts, self.evidence, self.snap["source_records"])
        self.assertEqual(rejected, [])
        self.assertEqual(len(kept), len(self.facts))

    def test_tampered_quote_rejected(self):
        ev = [dict(e) for e in self.evidence]
        ev[0]["quote"] = "tampered"
        _kept, rejected = gate_facts(self.facts, ev, self.snap["source_records"])
        self.assertTrue(rejected)

    def test_tampered_span_rejected(self):
        ev = [dict(e) for e in self.evidence]
        ev[0]["end"] = ev[0]["end"] + 1
        _kept, rejected = gate_facts(self.facts, ev, self.snap["source_records"])
        self.assertTrue(rejected)

    def test_wrong_source_sha_rejected(self):
        ev = [dict(e) for e in self.evidence]
        ev[0]["source_sha256"] = "0" * 64
        _kept, rejected = gate_facts(self.facts, ev, self.snap["source_records"])
        self.assertTrue(rejected)

if __name__ == "__main__":
    unittest.main()
