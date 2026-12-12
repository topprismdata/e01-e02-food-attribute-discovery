import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from stats_bootstrap import bootstrap_ci, paired_f1_diff_ci, rare_event_upper

class TestBootstrap(unittest.TestCase):
    def test_perfect_scores_ci_is_point(self):
        pred = {("P1", "a"), ("P2", "a")}
        gold = {("P1", "a"), ("P2", "a")}
        out = bootstrap_ci(pred, gold)
        self.assertEqual(out["precision_ci"], [1.0, 1.0])
        self.assertEqual(out["recall_ci"], [1.0, 1.0])

    def test_recall_perfect_when_gold_always_matched(self):
        pred = {("P1", "a"), ("P2", "a"), ("P2", "b")}
        gold = {("P1", "a"), ("P2", "a")}
        out = bootstrap_ci(pred, gold)
        self.assertEqual(out["recall_ci"], [1.0, 1.0])
        self.assertLess(out["precision_ci"][0], out["precision_ci"][1])

    def test_deterministic_same_seed(self):
        pred = {("P1", "a"), ("P2", "b"), ("P3", "a")}
        gold = {("P1", "a"), ("P2", "a")}
        self.assertEqual(bootstrap_ci(pred, gold), bootstrap_ci(pred, gold))

    def test_empty_pred_precision_zero(self):
        out = bootstrap_ci(set(), {("P1", "a")}, iterations=50)
        self.assertEqual(out["precision_ci"], [0.0, 0.0])
        self.assertEqual(out["iterations"], 50)

    def test_empty_products_ci_is_none_not_zero(self):
        out = bootstrap_ci(set(), set(), iterations=10)
        self.assertEqual(out["precision_ci"], [None, None])
        self.assertEqual(out["recall_ci"], [None, None])

    def test_rare_event_upper_zero_events(self):
        self.assertAlmostEqual(rare_event_upper(0, 100), 1 - 0.05 ** (1 / 100), places=6)
        self.assertIsNone(rare_event_upper(0, 0))

    def test_rare_event_upper_one_sided_consistent(self):
        import math
        def ref_upper(k, n):
            lo, hi = 0.0, 1.0
            for _ in range(80):
                mid = (lo + hi) / 2
                cdf = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k + 1))
                if cdf > 0.05:
                    lo = mid
                else:
                    hi = mid
            return hi
        for k, n in ((0, 100), (3, 100), (60, 100), (1, 10)):
            self.assertAlmostEqual(rare_event_upper(k, n), ref_upper(k, n), places=6)

    def test_paired_diff_weighted_resampling(self):
        import random
        gold = {("P1", "a"), ("P1", "b"), ("P1", "c"), ("P2", "a"),
                ("P3", "a"), ("P4", "a"), ("P5", "a"), ("P6", "a")}
        pred_a = set(gold)
        pred_b = {(p, a) for (p, a) in gold if p != "P1"}
        out = paired_f1_diff_ci(pred_a, pred_b, gold, iterations=200, seed=20261212)
        # independent weighted reference: draws counted with multiplicity
        def by_product(pairs):
            m = {}
            for pid, aid in pairs:
                m.setdefault(pid, set()).add(aid)
            return m
        ba, bb, bg = by_product(pred_a), by_product(pred_b), by_product(gold)
        products = sorted(set(ba) | set(bb) | set(bg))
        def f1(tp, pn, gn):
            p = tp / pn if pn else 0.0
            r = tp / gn if gn else 0.0
            return 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        rng = random.Random(20261212)
        diffs = []
        for _ in range(200):
            ta = tb = pa = pb = gn = 0
            for _i in range(len(products)):
                pid = rng.choice(products)
                ta += len(ba.get(pid, set()) & bg.get(pid, set()))
                tb += len(bb.get(pid, set()) & bg.get(pid, set()))
                pa += len(ba.get(pid, set()))
                pb += len(bb.get(pid, set()))
                gn += len(bg.get(pid, set()))
            diffs.append(f1(ta, pa, gn) - f1(tb, pb, gn))
        ordered = sorted(diffs)
        ref_ci = [ordered[int(0.025 * 200)], ordered[min(199, int(0.975 * 200))]]
        self.assertEqual(out["diff_ci"], ref_ci)

    def test_paired_diff_identical_preds_zero(self):
        pred = {("P1", "a"), ("P2", "b")}
        gold = {("P1", "a"), ("P2", "a")}
        out = paired_f1_diff_ci(pred, pred, gold, iterations=100)
        self.assertEqual(out["diff_ci"], [0.0, 0.0])

if __name__ == "__main__":
    unittest.main()
