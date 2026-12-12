import hashlib, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot, build_evidence_records, canonical_json
import contract_validator as cv

class TestFreezeMinors(unittest.TestCase):
    def test_validate_batch_dedupes_checker_codes(self):
        out = cv.validate_batch([], "evidence", graph_checker=lambda records: ["E_X"])
        combined = [c for e in out["errors"] for c in e["codes"]]
        self.assertEqual(combined, ["E_X"])

    def test_evidence_numbering_tiebreakers(self):
        rows = [
            {"product_id": "P1", "attribute_id": "food.flavor", "source_field": "title",
             "source_span": "Sweet", "span_start": 0, "span_end": 5, "split": "DEV"},
            {"product_id": "P1", "attribute_id": "food.brand", "source_field": "title",
             "source_span": "Acme", "span_start": 0, "span_end": 4, "split": "DEV"},
        ]
        a = build_evidence_records(rows, {"P1"})
        b = build_evidence_records(list(reversed(rows)), {"P1"})
        self.assertEqual([(r["evidence_id"], r["quote"]) for r in a],
                         [(r["evidence_id"], r["quote"]) for r in b])
        self.assertEqual(a[0]["quote"], "Acme")

    def test_snapshot_alias_isolation(self):
        extra = [{"subject_id": "P1:PKG", "product_id": "P1", "subject_kind": "PACKAGE",
                  "parent_id": "P1:PRODUCT", "quantity": 2, "count_unit": "bag",
                  "identity_evidence_ids": ["EV1"]}]
        rows = [{"product_id": "P1", "product_name": "Milk", "description": "", "specifications": ""}]
        snap = build_snapshot(rows, subjects_extra=extra)
        extra[0]["identity_evidence_ids"].append("EVIL")
        stored = [s for s in snap["subjects"] if s["subject_id"] == "P1:PKG"][0]
        self.assertEqual(stored["identity_evidence_ids"], ["EV1"])

    def test_snapshot_outputs_hashes_exposed(self):
        rows = [{"product_id": "P1", "product_name": "Milk", "description": "", "specifications": ""}]
        snap = build_snapshot(rows)
        expect = hashlib.sha256(canonical_json(snap["products"])).hexdigest()
        self.assertEqual(snap["outputs_sha256"]["products"], expect)

if __name__ == "__main__":
    unittest.main()
