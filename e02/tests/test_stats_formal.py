import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from stats_formal import (
    stratified_f1_diff_ci,
    unsafe_rate_diff_ci,
    relative_risk_reduction,
    non_inferiority_ok,
    load_cohort_clusters,
)


def _pairs(pid, aids):
    return {(pid, a) for a in aids}


class TestStratifiedFormalStats(unittest.TestCase):
    def test_zero_denominator_is_na_not_zero(self):
        # A arm has no predictions -> F1 undefined (protocol: zero denominator NA)
        gold = _pairs("P1", ["a"])
        out = stratified_f1_diff_ci(set(), set(), gold,
                                    families={"P1": "F1"})
        self.assertIsNone(out["point_diff"])
        self.assertEqual(out["diff_ci"], [None, None])
        self.assertEqual(out["valid_iterations"], 0)
        self.assertEqual(out["na_iterations"], out["iterations"])

    def test_single_family_resampling_preserves_point(self):
        gold = _pairs("P1", ["a", "b"])
        pred_a = _pairs("P1", ["a"])
        pred_b = _pairs("P1", ["b"])
        out = stratified_f1_diff_ci(pred_a, pred_b, gold,
                                    families={"P1": "F1"}, iterations=50)
        self.assertEqual(out["valid_iterations"], 50)
        self.assertAlmostEqual(out["diff_ci"][0], out["point_diff"], places=12)
        self.assertAlmostEqual(out["diff_ci"][1], out["point_diff"], places=12)
        self.assertEqual(out["n_families"], 1)

    def test_family_cluster_weighted_resampling_matches_reference(self):
        # two families; family FA has 1 product with 2 gold facts, FB 1 product 1 fact
        gold = _pairs("P1", ["a", "b"]) | _pairs("P2", ["a"])
        pred_a = _pairs("P1", ["a"]) | _pairs("P2", ["a"])
        pred_b = _pairs("P1", ["b"])
        families = {"P1": "FA", "P2": "FB"}
        strata = {"FA": "s1", "FB": "s1"}
        out = stratified_f1_diff_ci(pred_a, pred_b, gold, families=families,
                                    strata=strata, iterations=100, seed=7)
        # independent reference: resample families, accumulate full cluster counts
        import random
        fams = ["FA", "FB"]
        rng = random.Random(7)
        diffs = []
        for _ in range(100):
            ta = tb = pa = pb = gn = 0
            for _i in range(2):
                f = rng.choice(fams)
                if f == "FA":
                    ta += 1; pa += 1; tb += 1; pb += 1; gn += 2
                else:
                    ta += 1; pa += 1; tb += 0; pb += 0; gn += 1
            def f1(tp, pre, g):
                if pre == 0 or g == 0:
                    return None
                p = tp / pre
                r = tp / g
                return 2 * p * r / (p + r) if (p + r) else None
            fa, fb = f1(ta, pa, gn), f1(tb, pb, gn)
            if fa is not None and fb is not None:
                diffs.append(fa - fb)
        ordered = sorted(diffs)
        n = len(ordered)
        exp = [ordered[int(0.025 * n)], ordered[min(n - 1, int(0.975 * n))]]
        self.assertEqual(out["valid_iterations"], n)
        self.assertEqual(out["diff_ci"], exp)

    def test_strata_resampled_within_stratum(self):
        gold = _pairs("P1", ["a"]) | _pairs("P2", ["a"])
        pred_a = set(gold)
        pred_b = _pairs("P2", ["a"])
        out = stratified_f1_diff_ci(pred_a, pred_b, gold,
                                    families={"P1": "FA", "P2": "FB"},
                                    strata={"FA": "dev", "FB": "eval"},
                                    iterations=25, seed=3)
        self.assertEqual(out["strata"], {"dev": 1, "eval": 1})
        self.assertEqual(out["valid_iterations"], 25)
        # each stratum has one family -> every draw has both families -> deterministic
        self.assertAlmostEqual(out["point_diff"], out["diff_ci"][0], places=12)

    def test_one_sided_bonferroni_alpha(self):
        # every family has the same positive A-B gap -> lower bound must be > 0
        gold = set()
        pred_a = set()
        pred_b = set()
        families = {}
        for i in (1, 2, 3, 4):
            pid = "P%d" % i
            gold |= _pairs(pid, ["a", "b"])
            pred_a |= _pairs(pid, ["a", "b"])
            pred_b |= _pairs(pid, ["a"])
            families[pid] = "F%d" % i
        out = stratified_f1_diff_ci(pred_a, pred_b, gold, families=families,
                                    iterations=200, seed=11, alpha=0.025)
        self.assertEqual(out["alpha"], 0.025)
        self.assertLessEqual(out["one_sided_lower"], out["one_sided_upper"])
        self.assertGreater(out["one_sided_lower"], 0.0)
        self.assertGreater(out["point_diff"], 0.0)
        # two-sided CI uses alpha/2 tails; one-sided bounds use alpha / 1-alpha
        self.assertLessEqual(out["diff_ci"][0], out["one_sided_lower"])
        self.assertLessEqual(out["one_sided_upper"], out["diff_ci"][1])

    def test_manifest_loader_reads_families_and_strata(self):
        import json
        manifest = os.path.join(os.path.dirname(__file__), "..", "reports",
                                "cohort_manifest_e02.json")
        families, strata = load_cohort_clusters(manifest)
        self.assertEqual(len(families), 80)
        self.assertEqual(len(set(families.values())), 80)
        self.assertEqual(sorted(set(strata.values())), ["dev", "eval", "stress"])
        with open(manifest, encoding="utf-8") as fh:
            raw = json.load(fh)
        product_stratum = {pid: s for s in ("dev", "eval", "stress")
                           for pid in raw[s]}
        by_fam = {}
        for pid, fam in families.items():
            self.assertIn(fam, strata)
            by_fam.setdefault(fam, set()).add(product_stratum[pid])
        self.assertTrue(all(len(s) == 1 for s in by_fam.values()))

    def test_manifest_loader_rejects_family_split_across_strata(self):
        import tempfile, json
        manifest = {"dev": ["P1"], "eval": ["P2"], "stress": [],
                    "families": {"F1": ["P1", "P2"]}}
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "manifest.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh)
            with self.assertRaises(ValueError) as ctx:
                load_cohort_clusters(path)
            self.assertIn("FAMILY_SPLIT_ACROSS_STRATA", str(ctx.exception))

    def test_manifest_loader_rejects_product_in_two_families(self):
        import tempfile, json
        manifest = {"dev": ["P1"], "eval": ["P2"], "stress": [],
                    "families": {"F1": ["P1"], "F2": ["P1", "P2"]}}
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "manifest.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh)
            with self.assertRaises(ValueError) as ctx:
                load_cohort_clusters(path)
            self.assertIn("PRODUCT_IN_MULTIPLE_FAMILIES", str(ctx.exception))

    def test_risk_diff_and_zero_relative_none(self):
        ca = {"P1": (0, 10), "P2": (1, 10)}
        cb = {"P1": (0, 10), "P2": (0, 10)}
        out = unsafe_rate_diff_ci(ca, cb, families={"P1": "F1", "P2": "F2"},
                                  iterations=100, seed=5)
        self.assertAlmostEqual(out["point_diff"], 0.05)
        self.assertIsNotNone(out["one_sided_lower"])
        # C risk = 0 -> relative risk reduction must be NA (None), not 1.0/0
        self.assertIsNone(relative_risk_reduction({"P1": (0, 10)}, {"P1": (0, 10)}))

    def test_risk_diff_zero_denominator_na(self):
        out = unsafe_rate_diff_ci({"P1": (0, 0)}, {"P1": (0, 0)},
                                  families={"P1": "F1"}, iterations=10)
        self.assertIsNone(out["point_diff"])
        self.assertEqual(out["diff_ci"], [None, None])


    def test_non_inferiority_boundary(self):
        self.assertTrue(non_inferiority_ok(-0.03, 0.03))
        self.assertFalse(non_inferiority_ok(-0.0301, 0.03))
        self.assertIsNone(non_inferiority_ok(None, 0.03))

if __name__ == "__main__":
    unittest.main()
