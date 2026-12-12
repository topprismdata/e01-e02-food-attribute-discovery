import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from ingest import validate_graph

def subj(sid, pid="P1.PH", kind="PRODUCT", parent=None, qty=None, unit=None, ev=None):
    return {"subject_id": sid, "product_id": pid, "subject_kind": kind,
            "parent_id": parent, "quantity": qty, "count_unit": unit,
            "identity_evidence_ids": ev or []}

class TestGraph(unittest.TestCase):
    def test_valid_tree(self):
        graph = [subj("P1.PH:PRODUCT"),
                 subj("P1.PH:PKG1", kind="PACKAGE", parent="P1.PH:PRODUCT", qty=4, unit="bag")]
        self.assertEqual(validate_graph(graph), [])

    def test_orphan_rejected(self):
        graph = [subj("P1.PH:PRODUCT"), subj("P1.PH:PKG1", kind="PACKAGE", parent="NOPE", qty=4, unit="bag")]
        self.assertIn("E_ORPHAN", validate_graph(graph))

    def test_cycle_rejected(self):
        graph = [subj("A", kind="PACKAGE", parent="B", qty=1, unit="x"),
                 subj("B", kind="PACKAGE", parent="A", qty=1, unit="x"),
                 subj("P1.PH:PRODUCT")]
        self.assertIn("E_CYCLE", validate_graph(graph))

    def test_duplicate_id_rejected(self):
        graph = [subj("P1.PH:PRODUCT"), subj("P1.PH:PRODUCT")]
        self.assertIn("E_DUPLICATE", validate_graph(graph))

    def test_two_roots_rejected(self):
        graph = [subj("P1.PH:PRODUCT"), subj("P1.PH:PRODUCT2")]
        self.assertIn("E_ROOT", validate_graph(graph))

    def test_cross_product_parent_rejected(self):
        graph = [subj("P1.PH:PRODUCT"), subj("P2.PH:PRODUCT", pid="P2.PH"),
                 subj("P1.PH:PKG1", kind="PACKAGE", parent="P2.PH:PRODUCT", qty=1, unit="bag")]
        self.assertIn("E_CROSS_PRODUCT", validate_graph(graph))

    def test_nonpositive_quantity_rejected(self):
        graph = [subj("P1.PH:PRODUCT"),
                 subj("P1.PH:PKG1", kind="PACKAGE", parent="P1.PH:PRODUCT", qty=0, unit="bag")]
        self.assertIn("E_QUANTITY", validate_graph(graph))

    def test_evidence_wrong_product_rejected(self):
        graph = [subj("P1.PH:PRODUCT", ev=["EV-X"])]
        errs = validate_graph(graph, evidence_by_product={"P1.PH": {"EV1"}})
        self.assertIn("E_ORPHAN", errs)

if __name__ == "__main__":
    unittest.main()
