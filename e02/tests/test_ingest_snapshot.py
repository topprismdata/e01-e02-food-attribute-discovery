import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import build_snapshot, load_product_rows

ROWS = [
    {"product_id": "P2.PH", "product_name": "Beta Bar", "description": "", "specifications": "null"},
    {"product_id": "P1.PH", "product_name": "Alpha Milk 500g", "description": "Fresh milk", "specifications": "12 bags"},
]

class TestSnapshot(unittest.TestCase):
    def test_deterministic_snapshot_id(self):
        a = build_snapshot(ROWS)
        b = build_snapshot(list(reversed(ROWS)))
        self.assertEqual(a["snapshot_id"], b["snapshot_id"])
        self.assertEqual(a["source_records"], b["source_records"])

    def test_null_three_states_preserved(self):
        snap = build_snapshot(ROWS)
        by_id = {r["source_id"]: r for r in snap["source_records"]}
        self.assertEqual(by_id["P2.PH:specifications"]["raw_text"], "null")
        self.assertEqual(by_id["P2.PH:description"]["raw_text"], "")
        self.assertEqual(by_id["P2.PH:description"]["missing_reason"], "EMPTY_SOURCE")

    def test_subject_change_changes_snapshot(self):
        extra = [{"subject_id": "P1.PH:PKG1", "product_id": "P1.PH", "subject_kind": "PACKAGE",
                  "parent_id": "P1.PH:PRODUCT", "quantity": 48, "count_unit": "bag",
                  "identity_evidence_ids": []}]
        a = build_snapshot(ROWS, subjects_extra=extra)
        extra2 = [dict(extra[0], quantity=24)]
        b = build_snapshot(ROWS, subjects_extra=extra2)
        self.assertNotEqual(a["snapshot_id"], b["snapshot_id"])

if __name__ == "__main__":
    unittest.main()
