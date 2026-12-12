import csv, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot, build_evidence_records, verify_source_fields
import contract_validator as cv

class TestVerifyAndBatch(unittest.TestCase):
    def test_tc11_not_checked_without_graph_checker(self):
        out = cv.validate_batch([], "evidence")
        self.assertEqual(out["reference_existence"], "NOT_CHECKED")
        self.assertEqual(out["graph_validation"], "NOT_CHECKED")

    def test_tc05_12_candidate_subjects_isolated(self):
        rows = [{"product_id": "P1", "product_name": "Milk", "description": "d", "specifications": "s"}]
        cand = [{"subject_id": "P1:ARM", "product_id": "P1", "subject_kind": "PACKAGE",
                 "parent_id": "P1:PRODUCT", "quantity": 9, "count_unit": "bottle",
                 "identity_evidence_ids": []}]
        base = build_snapshot(rows)
        with_cand = build_snapshot(rows, candidate_subjects=cand)
        self.assertEqual(base["snapshot_id"], with_cand["snapshot_id"])
        self.assertEqual(with_cand["subjects"], base["subjects"])
        self.assertEqual(len(with_cand["candidate_subjects_isolated"]), 1)

    def test_tc05_10_stable_truncation_caught(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "src.csv")
            with open(path, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["product_id", "product_name", "description", "specifications"])
                w.writerow(["P1", "Milk", "A very long description text here", "500g"])
            full = build_snapshot([{"product_id": "P1", "product_name": "Milk",
                                    "description": "A very long description text here",
                                    "specifications": "500g"}])
            truncated = build_snapshot([{"product_id": "P1", "product_name": "Milk",
                                         "description": "A very", "specifications": "500g"}])
            self.assertEqual(verify_source_fields(path, full), [])
            self.assertTrue(verify_source_fields(path, truncated))

    def test_evidence_records_deterministic_and_filtered(self):
        rows = [
            {"product_id": "P2", "attribute_id": "food.flavor", "source_field": "title",
             "source_span": "Sweet", "span_start": 0, "span_end": 5, "split": "DEV"},
            {"product_id": "P1", "attribute_id": "food.brand", "source_field": "title",
             "source_span": "Acme", "span_start": 0, "span_end": 4, "split": "EVAL"},
            {"product_id": "PX", "attribute_id": "food.brand", "source_field": "title",
             "source_span": "Other", "span_start": 0, "span_end": 5, "split": "EVAL"},
        ]
        recs = build_evidence_records(rows, {"P1", "P2"})
        self.assertEqual([r["evidence_id"] for r in recs], ["EV0001", "EV0002"])
        self.assertEqual(recs[0]["product_id"], "P1")
        self.assertEqual(recs[0]["quote"], "Acme")

if __name__ == "__main__":
    unittest.main()
