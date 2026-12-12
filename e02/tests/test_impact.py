import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from impact import analyze_impact, build_channel_view, dependency_closure

def rec(aid, types, policy=None):
    r = {"attribute_id": aid, "applicability": types, "version": "v1",
         "definition": aid, "state_policy": policy or {}}
    return r

def attrs_before():
    return {
        "food.net_content": rec("food.net_content", ["dairy"], {"scoring_policy": "STRUCTURAL_ONLY"}),
        "food.net_mass": rec("food.net_mass", ["dairy"]),
        "food.volume": rec("food.volume", ["dairy"]),
        "food.net_count": rec("food.net_count", ["dairy"]),
        "food.brand": rec("food.brand", ["dairy", "snack_candy"]),
        "food.total_weight": rec("food.total_weight", ["dairy"]),
    }

class TestImpact(unittest.TestCase):
    def test_kt15_applicability_expansion_includes_new_products(self):
        before = attrs_before()
        after = copy.deepcopy(before)
        after["food.net_mass"]["applicability"] = ["dairy", "snack_candy"]
        after["food.net_mass"]["version"] = "v2"
        products = [
            {"product_id": "P1", "product_type": "dairy"},
            {"product_id": "P2", "product_type": "snack_candy"},
            {"product_id": "P3", "product_type": "beverage"},
        ]
        facts = {"P1": [{"attribute_id": "food.net_mass", "normalized_value": "500"}],
                 "P2": [], "P3": [{"attribute_id": "food.net_content", "normalized_value": None}]}
        report = analyze_impact(before, after, products, facts)
        self.assertIn("P2", report["affected_product_ids"])
        self.assertNotIn("P3", report["affected_product_ids"])
        self.assertIn("food.net_content", report["closure"])
        self.assertIn("food.volume", report["closure"])

    def test_kt23_incremental_equals_full_oracle(self):
        before = attrs_before()
        after = copy.deepcopy(before)
        after["food.net_mass"]["applicability"] = ["dairy", "snack_candy"]
        after["food.net_mass"]["version"] = "v2"
        products = [
            {"product_id": "P1", "product_type": "dairy"},
            {"product_id": "P2", "product_type": "snack_candy"},
        ]
        facts = {"P1": [{"attribute_id": "food.net_mass", "normalized_value": "500"},
                        {"attribute_id": "food.net_content", "normalized_value": None}],
                 "P2": [{"attribute_id": "food.net_mass", "normalized_value": "250"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertTrue(report["incremental_equals_full"])
        self.assertEqual(report["oracle_scored"], report["incremental_scored"])

    def test_dependency_closure_via_constraints(self):
        attrs = attrs_before()
        closure = dependency_closure(attrs, ["food.total_weight"],
                                     constraints=[{"source_attribute_id": "food.net_mass",
                                                   "target_attribute_id": "food.total_weight"}])
        self.assertIn("food.net_mass", closure)
        self.assertIn("food.net_content", closure)

    def test_channel_view_from_scored(self):
        scored = {"P1": ["food.net_mass"]}
        facts = {"P1": [{"attribute_id": "food.net_mass", "normalized_value": "500"}]}
        view = build_channel_view(scored, facts)
        self.assertEqual(view["P1"]["food.net_mass"], "500")

    def test_unit_only_change_detected_semantically(self):
        before = attrs_before()
        after = copy.deepcopy(before)
        after["food.net_mass"]["canonical_unit"] = "kg"
        after["food.net_mass"]["version"] = "v2"
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"attribute_id": "food.net_mass", "normalized_value": "500"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertTrue(report["incremental_equals_full"])
        self.assertIn("P1", report["semantic_changed_products"])
        self.assertTrue(report["semantic_equals_full"])

    def test_unit_migration_recomputes_fact_values(self):
        before = attrs_before()
        before["food.net_mass"]["canonical_unit"] = "g"
        after = copy.deepcopy(before)
        after["food.net_mass"]["canonical_unit"] = "kg"
        after["food.net_mass"]["version"] = "v2"
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": "500", "unit": "g", "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertTrue(report["migration_verified"])
        mig = [m for m in report["migrated_facts"] if m["attribute_id"] == "food.net_mass"]
        self.assertEqual(len(mig), 1)
        self.assertEqual(mig[0]["to_value"], "0.5")
        self.assertEqual(mig[0]["to_unit"], "kg")
        self.assertEqual(report["semantic_metadata_impact_coverage"],
                         report["semantic_equals_full"])

    def test_policy_change_republishes_facts_to_review(self):
        before = attrs_before()
        after = copy.deepcopy(before)
        after["food.net_mass"]["state_policy"] = {"publish": "review_all"}
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": "500", "unit": "g", "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertIn("P1", report["publishability_changed_products"])
        repub = [f for f in report["republished_facts"] if f["attribute_id"] == "food.net_mass"]
        self.assertEqual(repub[0]["decision_after"], "REVIEW")
        self.assertEqual(repub[0]["status_after"], "ASSERTED")

    def test_channel_after_consumes_migrated_values(self):
        before = attrs_before()
        before["food.net_mass"]["canonical_unit"] = "g"
        after = copy.deepcopy(before)
        after["food.net_mass"]["canonical_unit"] = "kg"
        after["food.net_mass"]["version"] = "v2"
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": None, "unit": "g",
                         "value": {"type": "DECIMAL", "decimal": "500"}, "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertTrue(report["migration_verified"])
        self.assertEqual(report["channel_after"]["P1"]["food.net_mass"], "0.5")

    def test_evidence_policy_only_change_republishes(self):
        before = attrs_before()
        before["food.net_mass"]["state_policy"] = {"publish": "auto"}
        before["food.net_mass"]["evidence_policy"] = {"publish": "auto"}
        after = copy.deepcopy(before)
        after["food.net_mass"]["evidence_policy"] = {"publish": "review_all"}
        products = [{"product_id": "P1", "product_type": "dairy"}]
        facts = {"P1": [{"fact_id": "F1", "attribute_id": "food.net_mass",
                         "normalized_value": "500", "unit": "g", "status": "ASSERTED"}]}
        report = analyze_impact(before, after, products, facts)
        self.assertIn("P1", report["publishability_changed_products"])

if __name__ == "__main__":
    unittest.main()
