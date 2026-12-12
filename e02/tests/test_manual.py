import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from manual_gen import build_manual

METRICS = {
    "tp": 2, "pred_pairs": 3, "gold_pairs": 4,
    "precision": 0.66, "recall": 0.5, "f1": 0.57,
    "value_tp": 1, "value_precision": 0.33, "value_recall": 0.25, "value_f1": 0.28,
    "snapshot_id": "abc123snapshot",
    "gate": {"kept": 3, "rejected": 0},
    "bootstrap": {"seed": 20261212, "precision_ci": [0.5, 0.8],
                  "recall_ci": [0.3, 0.7], "f1_ci": [0.4, 0.65]},
    "per_attribute": {
        "food.brand": {"tp": 1, "pred": 1, "gold": 2, "precision": 1.0, "recall": 0.5},
    },
}

class TestManual(unittest.TestCase):
    def test_manual_contains_status_and_metrics(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "MANUAL.html")
            build_manual(METRICS, out)
            page = open(out, encoding="utf-8").read()
            self.assertIn("DEV_NOT_FORMAL", page)
            self.assertIn("abc123snapshot", page)
            self.assertIn("food.brand", page)
            self.assertIn("HOLD", page)

if __name__ == "__main__":
    unittest.main()
