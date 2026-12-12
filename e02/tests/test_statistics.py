import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from stats_bootstrap import bootstrap_ci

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

if __name__ == "__main__":
    unittest.main()
