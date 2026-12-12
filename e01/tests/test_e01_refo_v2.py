import unittest

from e01.build_refo_v2 import find_brand_evidence, find_evidence


def fields(title="", description="", specifications=""):
    return {"title": title, "description": description,
            "specifications": specifications}


class TestNegativeControls(unittest.TestCase):
    def test_caffeine_free_is_claim_not_quantity(self):
        self.assertIsNone(find_evidence("food.caffeine_content",
                                        fields(title="Caffeine Free Coffee")))
        self.assertIsNotNone(find_evidence("food.caffeine_claim",
                                           fields(title="Caffeine Free Coffee")))

    def test_lactose_free_is_claim_not_quantity(self):
        self.assertIsNone(find_evidence("food.lactose",
                                        fields(title="Không lactose")))
        self.assertIsNotNone(find_evidence("food.lactose_claim",
                                           fields(title="Không lactose")))

    def test_sea_salt_ingredient_is_not_salt_content(self):
        self.assertIsNone(find_evidence(
            "food.salt_content",
            fields(specifications="Ingredients: Sea Salt, Water")))

    def test_no_trans_fat_is_not_total_fat(self):
        self.assertIsNone(find_evidence("food.total_fat",
                                        fields(title="No Trans Fat Cookies")))

    def test_net_carbs_is_not_total_carbohydrate(self):
        self.assertIsNone(find_evidence("food.carbohydrate",
                                        fields(title="Net Carbs 3.2g")))

    def test_sodium_caseinate_is_not_sodium_content(self):
        self.assertIsNone(find_evidence(
            "food.sodium", fields(specifications="Sodium Caseinate")))

    def test_recipe_volume_is_not_net_volume(self):
        self.assertIsNone(find_evidence(
            "food.volume", fields(description="Recipe: Add 200mL Milk")))

    def test_unsweetened_cocoa_is_not_sugar_claim(self):
        self.assertIsNone(find_evidence(
            "food.sugar_claim",
            fields(specifications="Ingredients: Unsweetened Cocoa Powder")))

    def test_generic_title_has_no_explicit_brand(self):
        state, span = find_brand_evidence("Generic Product Title", {"nisshin", "nestle"})
        self.assertEqual(state, "INFERRED_PENDING")
        self.assertIsNone(span)

    def test_explicit_brand_found(self):
        state, span = find_brand_evidence("Nisshin Soft Panko 200g", {"nisshin"})
        self.assertEqual(state, "EXPLICIT")
        self.assertEqual(span.lower(), "nisshin")

    def test_manufacturer_or_trader_not_manufacturer_evidence(self):
        self.assertIsNone(find_evidence(
            "food.manufacturer",
            fields(specifications="Manufacturer Or Trader Name: XYZ Trading")))

    def test_manufactured_by_is_evidence(self):
        hit = find_evidence("food.manufacturer",
                            fields(specifications="Manufactured by XYZ Co Ltd"))
        self.assertIsNotNone(hit)
        self.assertEqual(hit["field"], "specifications")


class TestPositiveControls(unittest.TestCase):
    def test_caffeine_quantity_matches(self):
        hit = find_evidence("food.caffeine_content",
                            fields(specifications="Caffeine 12mg per serving"))
        self.assertIsNotNone(hit)

    def test_ingredients_label_matches(self):
        hit = find_evidence("food.ingredients",
                            fields(specifications="Ingredients: Rice, Water, Salt"))
        self.assertIsNotNone(hit)

    def test_form_label_in_specs_matches(self):
        hit = find_evidence("food.form",
                            fields(specifications="Form: Powder"))
        self.assertIsNotNone(hit)


class TestEvalUnits(unittest.TestCase):
    def test_parent_suppression_and_dev_isolation(self):
        from e01.build_refo_v2 import compute_eval_units
        records = [
            {"product_id": "1.PH", "split": "EVAL", "product_type_id": "dairy",
             "attribute_id": "food.milk_flavor"},
            {"product_id": "1.PH", "split": "EVAL", "product_type_id": "dairy",
             "attribute_id": "food.flavor"},
            {"product_id": "2.PH", "split": "EVAL",
             "product_type_id": "beverage_non_alcoholic",
             "attribute_id": "food.volume"},
            {"product_id": "2.PH", "split": "EVAL",
             "product_type_id": "beverage_non_alcoholic",
             "attribute_id": "food.net_content"},
            {"product_id": "3.PH", "split": "DEV", "product_type_id": "dairy",
             "attribute_id": "food.flavor"},
        ]
        rows = compute_eval_units(records, [])
        by_key = {(r["product_type_id"], r["canonical_attribute_id"]): r
                  for r in rows}
        self.assertTrue(by_key[("dairy", "food.milk_flavor")]["scoring_eligible"])
        self.assertFalse(by_key[("dairy", "food.flavor")]["scoring_eligible"])
        self.assertTrue(by_key[("beverage_non_alcoholic", "food.volume")]["scoring_eligible"])
        self.assertFalse(by_key[("beverage_non_alcoholic", "food.net_content")]["scoring_eligible"])
        eligible = [r for r in rows if r["scoring_eligible"]]
        self.assertEqual(len(eligible), 2)
        self.assertIn("PARENT", by_key[("dairy", "food.flavor")]["exclusion_reason"])
        self.assertIn("STRUCTURAL", by_key[("beverage_non_alcoholic", "food.net_content")]["exclusion_reason"])
        self.assertEqual(by_key[("dairy", "food.milk_flavor")]["exclusion_reason"], "")


class TestFinalizeDecisions(unittest.TestCase):
    def test_apply_decisions(self):
        from e01.finalize_refo import apply_decisions
        records = [
            {"product_id": "1.PH", "attribute_id": "food.brand",
             "source_field": "title", "source_span": "Nisshin",
             "span_start": 0, "span_end": 7, "split": "DEV",
             "product_type_id": "dairy"},
            {"product_id": "2.PH", "attribute_id": "food.brand",
             "source_field": "title", "source_span": "Beta",
             "span_start": 0, "span_end": 4, "split": "EVAAL",
             "product_type_id": "dairy"},
            {"product_id": "2.PH", "attribute_id": "food.x",
             "source_field": "title", "source_span": "x",
             "span_start": 0, "span_end": 1, "split": "EVAL",
             "product_type_id": "dairy"},
            {"product_id": "3.PH", "attribute_id": "food.y",
             "source_field": "title", "source_span": "y",
             "span_start": 0, "span_end": 1, "split": "EVAL",
             "product_type_id": "dairy"},
        ]
        records[1]["split"] = "EVAL"
        verdicts = {
            "1": {"decision": "ACCEPT"},
            "2": {"decision": "ACCEPT"},
            "3": {"decision": "REJECT"},
            "4": {"decision": "RECLASSIFY", "reclassify_to": "food.volume"},
        }
        brand = {
            "1.PH": {"state": "EXPLICIT", "brand": "Nisshin", "span": "Nisshin"},
            "2.PH": {"state": "NOT_FOUND", "brand": "", "span": ""},
            "3.PH": {"state": "EXPLICIT", "brand": "Acme", "span": "Acme"},
        }
        fields = {
            "1.PH": {"title": "Nisshin Milk 1L", "description": "", "specifications": ""},
            "2.PH": {"title": "Beta Drink", "description": "", "specifications": ""},
            "3.PH": {"title": "Acme Snack Bar", "description": "", "specifications": ""},
        }
        final, stats = apply_decisions(records, verdicts, brand, fields)
        brand_pids = sorted(r["product_id"] for r in final
                            if r["attribute_id"] == "food.brand")
        self.assertEqual(brand_pids, ["1.PH", "3.PH"])
        self.assertFalse(any(r["attribute_id"] == "food.x" for r in final))
        moved = [r for r in final if r["product_id"] == "3.PH"
                 and r["attribute_id"] == "food.volume"]
        self.assertEqual(len(moved), 1)
        self.assertEqual(stats["reclassify"], 1)
        self.assertEqual(stats["reject"], 1)
        self.assertEqual(stats["brand_explicit"], 2)


class TestMergeSupplements(unittest.TestCase):
    def test_merge_adds_and_dedupes(self):
        from e01.merge_supplements import merge_supplements
        records = [{
            "product_id": "1.PH", "attribute_id": "food.flavor",
            "source_field": "title", "source_span": "Spicy",
            "span_start": 0, "span_end": 5, "split": "EVAL",
            "product_type_id": "snack_candy",
            "review_decision": "ACCEPTED_GPT_REVIEW",
            "reviewer_type": "LLM_RULE_V2",
        }]
        zeromatch = {"food.preparation_method": {"1.PH": "nấu cháo"}}
        evalopen = {
            "1.PH": {"food.flavor": "Spicy", "food.pungency": "Spicy"},
            "2.PH": {"food.brand": "Acme"},
        }
        fields = {
            "1.PH": {"title": "Spicy Snack nấu cháo", "description": "",
                     "specifications": ""},
            "2.PH": {"title": "Acme Bar", "description": "",
                     "specifications": ""},
        }
        meta = {
            "1.PH": {"split": "EVAL", "category": "snack_candy"},
            "2.PH": {"split": "EVAL", "category": "snack_candy"},
        }
        final, stats = merge_supplements(records, zeromatch, evalopen,
                                         fields, meta)
        keys = {(r["product_id"], r["attribute_id"]) for r in final}
        self.assertIn(("1.PH", "food.preparation_method"), keys)
        self.assertIn(("1.PH", "food.pungency"), keys)
        self.assertIn(("2.PH", "food.brand"), keys)
        self.assertEqual(stats["zeromatch_added"], 1)
        self.assertEqual(stats["open_added"], 2)
        self.assertEqual(stats["open_dup_skipped"], 1)
        self.assertEqual(stats["span_not_found"], 0)


class TestC007Helpers(unittest.TestCase):
    def test_dedupe_audit_counts_dropped(self):
        from e01.reconcile_c007 import dedupe_with_audit
        rec = {"product_id": "1.PH", "attribute_id": "food.net_mass",
               "source_field": "title", "source_span": "500g",
               "span_start": 10, "span_end": 14, "split": "EVAL",
               "product_type_id": "snack_candy"}
        deduped, dropped = dedupe_with_audit([dict(rec), dict(rec),
                                              dict(rec, span_start=20,
                                                   span_end=24)])
        self.assertEqual(len(deduped), 2)
        self.assertEqual(len(dropped), 1)

    def test_fat_label_spans_strict(self):
        from e01.reconcile_c007 import find_fat_label_spans
        text = ("Nutrition: Fat, total Approx. 0.8g per serving. "
                "Low fat snack, Fat 35.4g per 100g in table.")
        spans = find_fat_label_spans(text)
        self.assertEqual(len(spans), 2)
        self.assertTrue(all(text[s:e] == t for s, e, t in spans))
        self.assertEqual(find_fat_label_spans("low fat tasty snack"), [])


class TestApplyAdjudication(unittest.TestCase):
    def _rows(self):
        return [
            {"product_id": "1.PH", "stratum": "llm_kept",
             "human_state": "UNCERTAIN", "adjudicated_state": ""},
            {"product_id": "2.PH", "stratum": "llm_kept",
             "human_state": "INCLUDE", "adjudicated_state": ""},
            {"product_id": "3.PH", "stratum": "llm_rejected",
             "human_state": "EXCLUDE", "adjudicated_state": ""},
        ]

    def test_apply_owner_decisions(self):
        from e01.apply_adjudication import apply_owner_decisions
        rows, stats = apply_owner_decisions(
            self._rows(), {"1.PH": "INCLUDE", "2.PH": "INCLUDE"})
        by_pid = {r["product_id"]: r for r in rows}
        self.assertEqual(by_pid["1.PH"]["adjudicated_state"], "INCLUDE")
        self.assertEqual(by_pid["2.PH"]["adjudicated_state"], "INCLUDE")
        self.assertEqual(by_pid["3.PH"]["adjudicated_state"], "")
        self.assertEqual(stats["applied"], 2)

    def test_invalid_decisions_rejected(self):
        from e01.apply_adjudication import apply_owner_decisions
        with self.assertRaises(ValueError):
            apply_owner_decisions(self._rows(), {"9.PH": "INCLUDE"})
        with self.assertRaises(ValueError):
            apply_owner_decisions(self._rows(), {"1.PH": "MAYBE"})


class TestRefConfirmation(unittest.TestCase):
    def test_validate_complete_accept(self):
        from e01.apply_ref_confirmation import validate_review
        rows = [{"product_id": "1.PH", "human_decision": "ACCEPT"},
                {"product_id": "2.PH", "human_decision": "ACCEPT"}]
        stats = validate_review(rows)
        self.assertEqual(stats, {"total": 2, "accept": 2, "reject": 0})

    def test_validate_incomplete_and_invalid(self):
        from e01.apply_ref_confirmation import validate_review
        with self.assertRaises(ValueError):
            validate_review([{"product_id": "1.PH", "human_decision": ""}])
        with self.assertRaises(ValueError):
            validate_review([{"product_id": "1.PH",
                              "human_decision": "MAYBE"}])

    def test_validate_counts_rejects(self):
        from e01.apply_ref_confirmation import validate_review
        rows = [{"product_id": "1.PH", "human_decision": "ACCEPT"},
                {"product_id": "2.PH", "human_decision": "REJECT"}]
        stats = validate_review(rows)
        self.assertEqual(stats["reject"], 1)


class TestExpertReview(unittest.TestCase):
    def test_complete_accept(self):
        from e01.apply_expert_review import validate_expert_rows
        rows = [{"attribute_id": "food.brand", "expert_decision": "ACCEPT"},
                {"attribute_id": "food.energy", "expert_decision": "ACCEPT"}]
        stats = validate_expert_rows(rows)
        self.assertEqual(stats, {"total": 2, "accept": 2, "revise": 0})

    def test_incomplete_and_invalid(self):
        from e01.apply_expert_review import validate_expert_rows
        with self.assertRaises(ValueError):
            validate_expert_rows(
                [{"attribute_id": "food.brand", "expert_decision": ""}])
        with self.assertRaises(ValueError):
            validate_expert_rows(
                [{"attribute_id": "food.brand", "expert_decision": "MAYBE"}])

    def test_revise_counted(self):
        from e01.apply_expert_review import validate_expert_rows
        rows = [{"attribute_id": "food.brand", "expert_decision": "ACCEPT"},
                {"attribute_id": "food.energy", "expert_decision": "REVISE"}]
        self.assertEqual(validate_expert_rows(rows)["revise"], 1)


class TestSignoffBuilder(unittest.TestCase):
    def test_build_signoff(self):
        from e01.apply_signoff import build_signoff
        out = build_signoff("Owner Name", "a" * 64, "b" * 64)
        self.assertEqual(out["decision"], "APPROVED")
        self.assertEqual(out["approver"], "Owner Name")
        self.assertEqual(out["frozen_numbers"]["pilot_total"], 80)
        self.assertEqual(out["screening_protocol_sha256"], "a" * 64)
        self.assertEqual(out["evaluation_protocol_sha256"], "b" * 64)

    def test_empty_approver_rejected(self):
        from e01.apply_signoff import build_signoff
        with self.assertRaises(ValueError):
            build_signoff("", "a" * 64, "b" * 64)


if __name__ == "__main__":
    unittest.main()
