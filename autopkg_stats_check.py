"""Acceptance checks for autopkg_stats.py output (autopkg_stats.json).

Asserts the headline numbers of the full run plus regression checks for the
two bugs fixed after the first run:
  1. FOOD_RE trailing empty alternative matched every row.
  2. Dominant-count script bucket never classified Vietnamese text.
Run: python3 autopkg_stats_check.py  (exit 0 = all pass)
"""
import json
import sys

sys.path.insert(0, r"D:\projects")
import autopkg_stats as A

with open(r"D:\projects\autopkg_stats.json", encoding="utf-8") as fh:
    d = json.load(fh)

u = d["products_url"]
f = d["products_filepath"]
n = d["nodes"]
e = d["edges"]

checks = [
    ("url rows", u["rows"], 36927),
    ("filepath rows", f["rows"], 36927),
    ("url distinct ids", u["distinct_ids"], 36927),
    ("duplicate id rows url", u["duplicate_id_rows"], 0),
    ("market PH", u["markets"]["PH"], 8984),
    ("market TH", u["markets"]["TH"], 2664),
    ("url images http count", u["images_url"], 0),
    ("url images local count", u["images_local"], 36005),
    ("filepath images http count", f["images_url"], 36801),
    ("food candidates url", u["food_candidates"], 4246),
    ("food net url", u["food_candidates_excl_equipment"], 4156),
    ("equipment excluded", u["food_excluded_equipment"], 90),
    ("script vietnamese rows", u["scripts"].get("vietnamese_latin", 0), 5285),
    ("script thai rows", u["scripts"].get("thai", 0), 2656),
    ("nodes rows", n["rows"], 133920),
    ("nodes distinct ids", n["distinct_ids"], 133920),
    ("distinct node_type", len(n["type_counts"]), 6174),
    ("type_name dup pairs", n["type_name_dup_pairs"], 0),
    ("names multi type", n["names_multi_type"], 5420),
    ("edges rows", e["rows"], 565728),
    ("edges distinct", e["distinct_edges"], 565728),
    ("edges duplicate rows", e["duplicate_edge_rows"], 0),
    ("src orphan edges", e["src_orphan"], 0),
    ("dst orphan edges", e["dst_orphan"], 0),
    ("has_attribute edges", e["type_counts"]["has_attribute"], 246995),
    ("isolated nodes", d["edges_isolation"]["isolated_nodes"], 2),
    ("images equal on intersection", d["product_file_cross"]["images_equal_on_intersection"], 79),
    ("images differ on intersection", d["product_file_cross"]["images_differ_on_intersection"], 36848),
    ("kg product overlap", d["kg_product_overlap"]["overlap"], 36927),
]
failed = 0
for label, got, want in checks:
    ok = got == want
    if not ok:
        failed += 1
    print(f"{'PASS' if ok else 'FAIL'}  {label}: got={got} want={want}")

blob_ok = all(v["match"] for v in d["blob_check"].values())
print(f"{'PASS' if blob_ok else 'FAIL'}  blob sha match x3: {blob_ok}")
failed += 0 if blob_ok else 1

regressions = [
    ("FOOD_RE rejects non-food (empty-alternative regression)",
     A.FOOD_RE.search("Massage Slipper") is None),
    ("FOOD_RE accepts milk tea title",
     A.FOOD_RE.search("Tiger Sugar Yogurt Strawberry Brown Sugar Milk Tea 350ml") is not None),
    ("vietnamese pattern counts sample (bucket regression)",
     len(A.SCRIPT_PATTERNS["vietnamese_latin"].findall("cà phê sữa đá")) >= 5),
    ("node 110805 row in JSON",
     n["target_110805"]["node_name"] == "B.K-motor"),
]
for label, ok in regressions:
    print(f"{'PASS' if ok else 'FAIL'}  {label}")
    failed += 0 if ok else 1

print("failed:", failed)
assert failed == 0, f"{failed} checks failed"
print("ALL_CHECKS_PASS")
