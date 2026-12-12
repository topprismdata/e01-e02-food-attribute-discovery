import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from cohort import build_cohort, family_key

ROWS = [
    {"product_id": "P1.PH", "product_name": "Alpha Milk 500g"},
    {"product_id": "P2.PH", "product_name": "Alpha Milk 250g"},
    {"product_id": "P3.SG", "product_name": "Beta Tea Bags"},
    {"product_id": "P4.VN", "product_name": ""},
]

class TestCohort(unittest.TestCase):
    def test_family_key_groups_size_variants(self):
        self.assertEqual(family_key(ROWS[0]), family_key(ROWS[1]))
        self.assertNotEqual(family_key(ROWS[0]), family_key(ROWS[2]))

    def test_split_disjoint_complete_deterministic(self):
        a = build_cohort(ROWS)
        b = build_cohort(ROWS)
        self.assertEqual(a, b)
        dev, ev, stress = set(a["dev"]), set(a["eval"]), set(a["stress"])
        self.assertFalse(dev & ev)
        self.assertFalse(dev & stress)
        self.assertFalse(ev & stress)
        self.assertEqual(dev | ev | stress, {"P1.PH", "P2.PH", "P3.SG", "P4.VN"})

    def test_family_never_split(self):
        m = build_cohort(ROWS)
        fam = [v for v in m["families"].values() if "P1.PH" in v][0]
        self.assertIn("P2.PH", fam)
        splits = {s for s in ("dev", "eval", "stress") if set(fam) & set(m[s])}
        self.assertEqual(len(splits), 1)

if __name__ == "__main__":
    unittest.main()
