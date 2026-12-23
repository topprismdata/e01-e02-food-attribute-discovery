import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from formal_gates import evaluate_formal_gates


def _passing_kwargs():
    return dict(
        cb_f1_point=0.08, cb_f1_lower_025=0.02,
        c_minus_d_risk_point=0.04, c_minus_d_risk_lower_025=0.01,
        c_risk=0.05, d_risk=0.01,
        d_precision_lower_95=0.96, d_risk_upper_95=0.018,
        d_recall_diff_lower_95=-0.01,
    )


class TestFormalGates(unittest.TestCase):
    def test_all_gates_pass(self):
        out = evaluate_formal_gates(**_passing_kwargs())
        self.assertTrue(out["all_pass"], out)
        self.assertEqual(out["decision"], "PASS")
        self.assertTrue(all(g["pass"] for g in out["gates"].values()))
        self.assertTrue(all(g["status"] == "PASS" for g in out["gates"].values()))

    def test_f1_point_below_5pp_fails_even_with_positive_lower(self):
        kw = _passing_kwargs()
        kw["cb_f1_point"] = 0.04
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["all_pass"])
        self.assertFalse(out["gates"]["cb_f1_superiority"]["pass"])
        self.assertEqual(out["gates"]["cb_f1_superiority"]["status"], "FAIL")
        self.assertEqual(out["decision"], "FAIL")

    def test_f1_lower_not_above_zero_fails(self):
        kw = _passing_kwargs()
        kw["cb_f1_point"] = 0.10
        kw["cb_f1_lower_025"] = 0.0
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["gates"]["cb_f1_superiority"]["pass"])

    def test_risk_superiority_lower_must_be_positive(self):
        kw = _passing_kwargs()
        kw["c_minus_d_risk_lower_025"] = -0.001
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["gates"]["risk_superiority"]["pass"])

    def test_relative_risk_reduction_below_50pct_fails(self):
        kw = _passing_kwargs()
        kw["c_risk"] = 0.05
        kw["d_risk"] = 0.03  # 40% reduction
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["all_pass"])
        self.assertFalse(out["gates"]["relative_risk_reduction"]["pass"])

    def test_c_risk_zero_relative_is_na_not_claim(self):
        kw = _passing_kwargs()
        kw["c_risk"] = 0.0
        kw["d_risk"] = 0.0
        out = evaluate_formal_gates(**kw)
        gate = out["gates"]["relative_risk_reduction"]
        self.assertIsNone(gate["relative_reduction"])
        self.assertFalse(gate["pass"])
        self.assertEqual(gate["status"], "NOT_EVALUABLE")
        self.assertEqual(gate["reason"], "UNDECIDABLE_RELATIVE_RISK")
        self.assertFalse(out["all_pass"])
        self.assertEqual(out["decision"], "NOT_EVALUABLE")

    def test_d_precision_lower_bound_gate(self):
        kw = _passing_kwargs()
        kw["d_precision_lower_95"] = 0.94
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["gates"]["d_precision"]["pass"])

    def test_d_risk_upper_bound_gate(self):
        kw = _passing_kwargs()
        kw["d_risk_upper_95"] = 0.021
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["gates"]["d_risk"]["pass"])

    def test_recall_non_inferiority_gate(self):
        kw = _passing_kwargs()
        kw["d_recall_diff_lower_95"] = -0.031
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["gates"]["d_recall_non_inferiority"]["pass"])

    def test_none_inputs_fail_not_crash(self):
        kw = _passing_kwargs()
        kw["d_precision_lower_95"] = None
        out = evaluate_formal_gates(**kw)
        self.assertFalse(out["all_pass"])
        self.assertFalse(out["gates"]["d_precision"]["pass"])
        self.assertEqual(out["gates"]["d_precision"]["status"], "NOT_EVALUABLE")
        self.assertEqual(out["decision"], "NOT_EVALUABLE")

    def test_failed_gate_overrides_not_evaluable_as_fail(self):
        kw = _passing_kwargs()
        kw["c_risk"] = 0.0
        kw["d_risk"] = 0.0
        kw["d_precision_lower_95"] = 0.94
        out = evaluate_formal_gates(**kw)
        self.assertEqual(out["gates"]["relative_risk_reduction"]["status"],
                         "NOT_EVALUABLE")
        self.assertEqual(out["gates"]["d_precision"]["status"], "FAIL")
        self.assertEqual(out["decision"], "FAIL")
        self.assertFalse(out["all_pass"])


if __name__ == "__main__":
    unittest.main()
