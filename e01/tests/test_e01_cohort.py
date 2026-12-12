import unittest
from collections import Counter

from e01.cohort import family_key, group_families, select_cohort

CATS = ["beverage_non_alcoholic", "dairy", "condiment_sauce", "snack_candy", "grain_staple"]


def singleton_rows(per_cat=20):
    rows = []
    for cat in CATS:
        for i in range(per_cat):
            rows.append({
                "product_id": f"{cat[:2]}{i}.PH",
                "product_name": f"Unique {cat} Item{i} Variant{i}",
                "category": cat,
                "state": "INCLUDE",
            })
    return rows


class TestCohort(unittest.TestCase):
    def test_variants_same_family(self):
        a = {"product_id": "1.PH", "product_name": "Tiger Sugar Milk Tea 350ml Strawberry"}
        b = {"product_id": "2.PH", "product_name": "Tiger Sugar Milk Tea 500ml Strawberry"}
        self.assertEqual(family_key(a), family_key(b))

    def test_family_never_split(self):
        rows = [{"product_id": "1.PH", "product_name": "Tiger Sugar Milk Tea 350ml Strawberry",
                 "category": "snack_candy", "state": "INCLUDE"},
                {"product_id": "2.PH", "product_name": "Tiger Sugar Milk Tea 500ml Strawberry",
                 "category": "snack_candy", "state": "INCLUDE"}]
        rows += [{"product_id": f"{i}.PH", "product_name": f"Unique Item{i} Product{i}",
                  "category": "snack_candy", "state": "INCLUDE"} for i in range(10, 40)]
        out = select_cohort(rows, seed=20261212)
        dev = set(out["dev"])
        ev = set(out["eval"])
        split = (("1.PH" in dev and "2.PH" in ev)
                 or ("1.PH" in ev and "2.PH" in dev))
        self.assertFalse(split)

    def test_quota_counts(self):
        rows = singleton_rows(20)
        out = select_cohort(rows, seed=20261212)
        cat_of = {r["product_id"]: r["category"] for r in rows}
        dev_counts = Counter(cat_of[p] for p in out["dev"])
        eval_counts = Counter(cat_of[p] for p in out["eval"])
        self.assertEqual(len(out["dev"]), 24)
        self.assertEqual(len(out["eval"]), 56)
        for cat in CATS:
            if cat == "grain_staple":
                self.assertEqual((dev_counts[cat], eval_counts[cat]), (4, 12))
            else:
                self.assertEqual((dev_counts[cat], eval_counts[cat]), (5, 11))
        fams = group_families(rows)
        self.assertTrue(all(len(v) == 1 for v in fams.values()))


    def test_non_ascii_titles_are_singletons(self):
        a = {"product_id": "1.TH", "product_name": "ข้าวหอมมะลิพรีเมียม"}
        b = {"product_id": "2.TH", "product_name": "ขนมปังกรอบอบเนย"}
        self.assertNotEqual(family_key(a), family_key(b))
        self.assertFalse(family_key(a).startswith("@"))
        empty = {"product_id": "9.TH", "product_name": "1 2 3"}
        self.assertTrue(family_key(empty).startswith("singleton:"))

    def test_vietnamese_tokens_kept(self):
        a = {"product_id": "1.VN", "product_name": "Gạo Hữu Cơ 2kg"}
        self.assertIn("gạo", family_key(a).split("@")[0].split("-"))

    def test_cross_category_family_grouped(self):
        rows = [{"product_id": "1.PH", "product_name": "Tiger Sugar Milk Tea 350ml Strawberry",
                 "category": "beverage_non_alcoholic"},
                {"product_id": "2.PH", "product_name": "Tiger Sugar Milk Tea 500ml Strawberry",
                 "category": "dairy"}]
        fams = group_families(rows)
        joined = [sorted(v) for v in fams.values() if len(v) == 2]
        self.assertEqual(joined, [["1.PH", "2.PH"]])


if __name__ == "__main__":
    unittest.main()
