import unittest

from e01.screening import classify_rule, parse_llm_verdict
from e01.screening_audit import draw_audit_sample, wilson_lower


class TestScreening(unittest.TestCase):
    def test_malformed_verdict_becomes_uncertain(self):
        out = parse_llm_verdict("not json at all")
        self.assertEqual(out["state"], "UNCERTAIN")
        self.assertEqual(out["reason"], "malformed")

    def test_bad_state_becomes_uncertain(self):
        out = parse_llm_verdict('{"state": "MAYBE"}')
        self.assertEqual(out["state"], "UNCERTAIN")

    def test_null_fields_do_not_crash(self):
        row = {"product_id": "1.PH", "product_name": "Rice 1kg",
               "specifications": "null", "images": "[]"}
        out = classify_rule(row, {"keyword_lists": {"en": ["rice"]},
                                  "exclusion_lists": {"equipment": ["machine"]}})
        self.assertEqual(out["frame"], "candidate")

    def test_exclusion_wins_over_keyword(self):
        row = {"product_id": "2.PH", "product_name": "Coffee Machine Deluxe",
               "specifications": "12 cups", "images": "[]"}
        out = classify_rule(row, {"keyword_lists": {"en": ["coffee"]},
                                  "exclusion_lists": {"equipment": ["coffee machine"]}})
        self.assertEqual(out["frame"], "rule_excluded")
        self.assertEqual(out["reason"], "equipment")

    def test_wilson_seven_errors_of_150(self):
        w = wilson_lower(7, 150)
        self.assertTrue(w > 0.90)
        self.assertLess(w, 0.92)

    def test_not_hit_frame_is_sampled(self):
        results = ([{"product_id": f"c{i}.PH", "frame": "candidate", "state": "INCLUDE"} for i in range(200)]
                   + [{"product_id": f"n{i}.PH", "frame": "not_hit", "state": "EXCLUDE"} for i in range(150)])
        out = draw_audit_sample(results, seed=20261212)
        self.assertEqual(len(out["not_hit"]), 100)
        self.assertEqual(len(out["llm_kept"]), 150)


class TestAuditRows(unittest.TestCase):
    def test_build_audit_rows_joins_results(self):
        from e01.screening_audit import build_audit_rows
        labels = [{"product_id": "1.PH", "stratum": "llm_kept",
                   "human_state": "INCLUDE", "second_state": "",
                   "adjudicated_state": "", "annotator_id": "a1",
                   "second_annotator_id": "", "minutes": "3", "note": ""}]
        results = {"1.PH": {"state": "INCLUDE", "category": "dairy",
                            "reason": "judge_batch"}}
        rows = build_audit_rows(labels, results)
        self.assertEqual(rows[0]["final_state"], "INCLUDE")
        self.assertEqual(rows[0]["screening_state"], "INCLUDE")
        self.assertEqual(rows[0]["category"], "dairy")


class TestApplyVerdict(unittest.TestCase):
    def test_reason_and_evidence_preserved(self):
        from e01.screening import apply_verdict
        rec = {"product_id": "1.PH", "frame": "candidate", "state": "UNCERTAIN",
               "category": "", "reason": "llm_pending", "evidence_span": "rice",
               "food_identity_uncertain": False, "variant_unclear": False}
        out = apply_verdict(rec, {"state": "INCLUDE", "category": "grain_staple",
                                  "identity_uncertain": False,
                                  "reason": "title states 100% jasmine rice",
                                  "evidence_span": "100% jasmine rice"})
        self.assertEqual(out["reason"], "title states 100% jasmine rice")
        self.assertEqual(out["evidence_span"], "100% jasmine rice")
        self.assertEqual(out["category"], "grain_staple")

    def test_invalid_state_becomes_uncertain(self):
        from e01.screening import apply_verdict
        rec = {"product_id": "1.PH", "frame": "candidate", "state": "UNCERTAIN",
               "category": "", "reason": "llm_pending", "evidence_span": "x",
               "food_identity_uncertain": False, "variant_uncertain": False}
        out = apply_verdict(rec, {"state": "MAYBE"})
        self.assertEqual(out["state"], "UNCERTAIN")
        self.assertEqual(out["reason"], "malformed")


class TestGateHardening(unittest.TestCase):
    def test_precision_gate_incomplete_nulls(self):
        from e01.screening_audit import precision_gate
        labels = [{"stratum": "llm_kept", "human_state": "", "adjudicated_state": ""},
                  {"stratum": "llm_kept", "human_state": "INCLUDE", "adjudicated_state": ""}]
        out = precision_gate(labels)
        self.assertIsNone(out["precision_point"])
        self.assertIsNone(out["wilson_lower"])
        self.assertFalse(out["passed"])

    def test_merge_shards_exact_coverage(self):
        import json
        import os
        import tempfile
        from e01.screening import merge_shards
        with tempfile.TemporaryDirectory() as tmp:
            p1 = os.path.join(tmp, "v1.json")
            p2 = os.path.join(tmp, "v2.json")
            with open(p1, "w", encoding="utf-8") as fh:
                json.dump({"a.PH": {"state": "INCLUDE", "category": "dairy",
                                    "identity_uncertain": False}}, fh)
            with open(p2, "w", encoding="utf-8") as fh:
                json.dump({"b.PH": {"state": "EXCLUDE", "category": "",
                                    "identity_uncertain": False}}, fh)
            merged = merge_shards([p1, p2], {"a.PH", "b.PH"})
            self.assertEqual(len(merged), 2)
            with self.assertRaises(ValueError):
                merge_shards([p1, p1], {"a.PH", "b.PH"})

    def test_overwrite_guard_blocks_judged(self):
        import json
        import os
        import tempfile
        from e01.screening import assert_overwrite_allowed
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "food_screening_results.jsonl")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"product_id": "1.PH", "frame": "candidate",
                                     "state": "INCLUDE", "reason": "judge_batch"}) + "\n")
            with self.assertRaises(RuntimeError):
                assert_overwrite_allowed(path, verdicts_given=False, force=False)
            assert_overwrite_allowed(path, verdicts_given=False, force=True)
            assert_overwrite_allowed(path, verdicts_given=True, force=False)

    def test_draw_script_supplement(self):
        from e01.screening_audit import draw_script_supplement
        rows = ([{"product_id": f"t{i}.TH", "frame": "not_hit",
                  "title": f"ขนมกรอบอบ{i}"} for i in range(60)]
                + [{"product_id": f"v{i}.VN", "frame": "not_hit",
                    "title": f"Gạo Hữu Cơ Số{i}"} for i in range(60)]
                + [{"product_id": f"e{i}.PH", "frame": "not_hit",
                    "title": f"Plain Snack {i}"} for i in range(20)])
        out = draw_script_supplement(rows, seed=20261212)
        self.assertEqual(len(out["not_hit_thai"]), 50)
        self.assertEqual(len(out["not_hit_viet"]), 50)
        self.assertTrue(all(p.endswith(".TH") for p in out["not_hit_thai"]))


if __name__ == "__main__":
    unittest.main()
