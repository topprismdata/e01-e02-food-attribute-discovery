import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import total_units

def subj(sid, kind="PACKAGE", parent="P:PRODUCT", qty=None, unit=None, ev=None):
    return {"subject_id": sid, "product_id": "P", "subject_kind": kind,
            "parent_id": parent, "quantity": qty, "count_unit": unit,
            "identity_evidence_ids": ev or []}

ROOT = subj("P:PRODUCT", kind="PRODUCT", parent=None)

class TestTotalUnits(unittest.TestCase):
    def test_tc02_single_layer_48(self):
        graph = [ROOT, subj("P:PKG1", qty=48, unit="bag")]
        self.assertEqual(total_units(graph, "P:PRODUCT", "bag"), (48, None))

    def test_tc03_multi_layer_4x6(self):
        graph = [ROOT,
                 subj("P:BOX", qty=4, unit="bag"),
                 subj("P:BAG1", parent="P:BOX", qty=6, unit="bottle")]
        self.assertEqual(total_units(graph, "P:PRODUCT", "bottle"), (24, None))

    def test_tc04_unknown_quantity(self):
        graph = [ROOT, subj("P:PKG1", qty=None, unit="bag")]
        value, reason = total_units(graph, "P:PRODUCT", "bag")
        self.assertIsNone(value)
        self.assertTrue(reason)

    def test_tc05_variants_not_summed(self):
        graph = [ROOT,
                 subj("P:V1", kind="VARIANT", qty=6, unit="bottle"),
                 subj("P:V2", kind="VARIANT", qty=6, unit="bottle")]
        value, reason = total_units(graph, "P:PRODUCT", "bottle")
        self.assertIsNone(value)

    def test_zero_quantity_rejected(self):
        graph = [ROOT, subj("P:PKG1", qty=0, unit="bag")]
        value, reason = total_units(graph, "P:PRODUCT", "bag")
        self.assertIsNone(value)

    def test_negative_float_bool_quantity_rejected(self):
        for bad in (-4, 2.5, True):
            graph = [ROOT, subj("P:PKG1", qty=bad, unit="bag")]
            value, reason = total_units(graph, "P:PRODUCT", "bag")
            self.assertIsNone(value, bad)

    def test_cycle_returns_reason_not_crash(self):
        graph = [subj("X", parent="Y", qty=1, unit="x"),
                 subj("Y", parent="X", qty=1, unit="x")]
        self.assertEqual(total_units(graph, "X", "x"), (None, "E_CYCLE"))

    def test_product_fallback_needs_evidence(self):
        root = subj("P:PRODUCT", kind="PRODUCT", parent=None, qty=12, unit="bottle", ev=["EV1"])
        self.assertEqual(total_units([root], "P:PRODUCT", "bottle"), (12, None))
        root2 = subj("P:PRODUCT", kind="PRODUCT", parent=None, qty=12, unit="bottle")
        self.assertIsNone(total_units([root2], "P:PRODUCT", "bottle")[0])

if __name__ == "__main__":
    unittest.main()
