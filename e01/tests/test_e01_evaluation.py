import unittest

from e01.discovery_runner import assert_g1_passed
from e01.evaluation import compute_metrics


class TestMetrics(unittest.TestCase):
    def test_zero_denominator_not_applicable(self):
        out = compute_metrics([], [], [], {})
        self.assertEqual(out["M04"]["status"], "NOT_APPLICABLE")
        self.assertIsNone(out["M04"]["value"])

    def test_refn_only_not_counted_as_m08(self):
        ref_n = [{"attribute_id": "food.caffeine_content",
                  "canonical_name": "Caffeine Content", "synonyms": []}]
        props = [{"proposal_id": "p1", "canonical_name": "Caffeine Content",
                  "governance_action": "NEW"}]
        adj = {"p1": {"valid": True, "novel_validated": True}}
        out = compute_metrics(props, [], ref_n, adj)
        self.assertEqual(out["M08"]["numerator"], 0)

    def test_runner_refuses_without_g1(self):
        with self.assertRaises(RuntimeError):
            assert_g1_passed({"passed": False})


class TestRunDiscovery(unittest.TestCase):
    def test_malformed_output_recorded_as_failure(self):
        from e01.discovery_runner import run_discovery
        out = run_discovery([{"product_id": "1.PH"}], {"model": "m", "prompt_version": "v"},
                            lambda p, c: "not json", {"passed": True})
        self.assertEqual(out["proposals"], [])
        self.assertEqual(len(out["failures"]), 1)
        self.assertEqual(out["failures"][0]["product_id"], "1.PH")

    def test_missing_b10b_refused(self):
        from e01.discovery_runner import run_discovery
        with self.assertRaises(RuntimeError):
            run_discovery([{"product_id": "1.PH"}], {}, lambda p, c: "{}",
                          {"passed": True})

    def test_happy_path_preserves_reason_and_evidence(self):
        from e01.discovery_runner import run_discovery
        payload = ('{"proposals": [{"canonical_name": "Protein", '
                   '"governance_action": "NEW", "reason": "r1", '
                   '"evidence_span": "10g protein"}]}')
        out = run_discovery([{"product_id": "1.PH"}],
                            {"model": "m", "prompt_version": "v"},
                            lambda p, c: payload, {"passed": True})
        self.assertEqual(len(out["proposals"]), 1)
        self.assertEqual(out["proposals"][0]["product_id"], "1.PH")
        self.assertEqual(out["proposals"][0]["reason"], "r1")
        self.assertEqual(out["proposals"][0]["evidence_span"], "10g protein")


class TestParentChildScoring(unittest.TestCase):
    def test_milk_flavor_suppresses_parent_unit(self):
        from e01.evaluation import compute_metrics
        ref_o = [
            {"attribute_id": "food.flavor", "canonical_name": "Flavor",
             "synonyms": [], "applicable_product_types": ["dairy"]},
            {"attribute_id": "food.milk_flavor", "canonical_name": "Milk Flavor",
             "synonyms": [], "applicable_product_types": ["dairy"]},
        ]
        props = [{"proposal_id": "p1", "canonical_name": "Milk Flavor",
                  "governance_action": "NEW", "product_type": "dairy"}]
        adj = {"p1": {"valid": True}}
        out = compute_metrics(props, ref_o, [], adj)
        self.assertEqual(out["M02"]["denominator"], 1)
        self.assertEqual(out["M02"]["numerator"], 1)

    def test_net_volume_suppresses_net_content_unit(self):
        from e01.evaluation import compute_metrics
        ref_o = [
            {"attribute_id": "food.net_content", "canonical_name": "Net Content",
             "synonyms": [], "applicable_product_types": ["beverage_non_alcoholic"]},
            {"attribute_id": "food.volume", "canonical_name": "Net Volume",
             "synonyms": [], "applicable_product_types": ["beverage_non_alcoholic"]},
        ]
        props = [{"proposal_id": "p1", "canonical_name": "Net Volume",
                  "governance_action": "NEW",
                  "product_type": "beverage_non_alcoholic"}]
        adj = {"p1": {"valid": True}}
        out = compute_metrics(props, ref_o, [], adj)
        self.assertEqual(out["M02"]["denominator"], 1)
        self.assertEqual(out["M02"]["numerator"], 1)


class TestParentScoringMatrix(unittest.TestCase):
    def _metrics(self, ref_ids, proposal_names):
        from e01.evaluation import compute_metrics
        ref_o = []
        for aid in ref_ids:
            ref_o.append({"attribute_id": aid,
                          "canonical_name": aid.split(".", 1)[1].replace("_", " ").title(),
                          "synonyms": [], "applicable_product_types": ["dairy"]})
        name_of = {r["attribute_id"]: r["canonical_name"] for r in ref_o}
        props = []
        adj = {}
        for i, aid in enumerate(proposal_names):
            pid = f"p{i}"
            props.append({"proposal_id": pid, "canonical_name": name_of[aid],
                          "governance_action": "NEW", "product_type": "dairy"})
            adj[pid] = {"valid": True}
        return compute_metrics(props, ref_o, [], adj)

    def test_only_parent_found_scores_zero_when_child_required(self):
        out = self._metrics(["food.flavor", "food.milk_flavor"], ["food.flavor"])
        self.assertEqual(out["M02"]["denominator"], 1)
        self.assertEqual(out["M02"]["numerator"], 0)

    def test_both_parent_and_child_found_counts_once(self):
        out = self._metrics(["food.flavor", "food.milk_flavor"],
                            ["food.flavor", "food.milk_flavor"])
        self.assertEqual(out["M02"]["denominator"], 1)
        self.assertEqual(out["M02"]["numerator"], 1)

    def test_net_mass_and_count_two_units(self):
        out = self._metrics(["food.net_content", "food.net_mass", "food.net_count"],
                            ["food.net_mass", "food.net_count"])
        self.assertEqual(out["M02"]["denominator"], 2)
        self.assertEqual(out["M02"]["numerator"], 2)

    def test_net_content_alone_never_scores(self):
        out = self._metrics(["food.net_content"], ["food.net_content"])
        self.assertEqual(out["M02"]["status"], "NOT_APPLICABLE")


if __name__ == "__main__":
    unittest.main()
