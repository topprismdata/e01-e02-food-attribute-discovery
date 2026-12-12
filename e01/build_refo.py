"""Build REF-O from frozen cohort inputs via keyword observation pass (WP06).

Temporal independence: built from frozen cohort inputs before any discovery
output exists. Human review is recorded as PENDING in the freeze record.
"""
import csv
import hashlib
import json
import os
import re
import sys

csv.field_size_limit(sys.maxsize)
BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(os.path.dirname(BASE), "AutoPKG")

PATTERNS = {
    "food.manufacturer": ["manufactured by", "made by", "manufacturer", "producer", "生产商", "制造商", "nhà sản xuất", "ผู้ผลิต"],
    "food.net_mass": ["re:\\d+\\s*(g|kg|ml|l|oz)\\b"],
    "food.volume": ["re:\\d+\\s*(ml|l)\\b"],
    "food.serving_size": ["serving size", "servings per", "per serving", "每份", "khẩu phần"],
    "food.ingredients": ["ingredient", "配料", "thành phần", "ส่วนผสม"],
    "food.energy": ["kcal", "calorie", "energy", "能量", "热量", "năng lượng"],
    "food.protein": ["protein", "蛋白质", "đạm", "โปรตีน"],
    "food.total_fat": ["total fat", "fat content", "脂肪", "chất béo"],
    "food.carbohydrate": ["carbohydrate", "carbs", "碳水"],
    "food.total_sugars": ["sugar", "糖", "đường", "น้ำตาล"],
    "food.sodium": ["sodium", "钠", "natri", "โซเดียม"],
    "food.allergen_statement": ["contains", "allergen", "过敏", "dị ứng", "อาจมี", "mengandung"],
    "food.storage_conditions": ["storage", "refrigerate", "store in", "储存", "bảo quản", "เก็บรักษา", "simpan"],
    "food.shelf_life": ["shelf life", "expiry", "best before", "保质期", "有效期", "hạn sử dụng", "หมดอายุ"],
    "food.origin_country": ["made in", "country of origin", "origin", "原产", "xuất xứ"],
    "food.flavor": ["flavor", "flavour", "口味", "风味", "hương vị"],
    "food.packaging_type": ["packaging", "package", "包装", "bao bì", "บรรจุ"],
    "food.form": ["powder", "liquid", "solid", "粉末", "液体", "dạng bột", "dạng lỏng"],
    "food.total_weight": ["total weight", "gross weight", "总重量"],
    "food.added_sugars": ["added sugar", "添加糖", "đường thêm"],
    "food.key_ingredient": ["100%"],
    "food.salt_content": ["salt content", "salt", "食盐", "盐", "muối", "เกลือ"],
    "food.caffeine_content": ["caffeine", "咖啡因"],
    "food.sugar_claim": ["no added sugar", "sugar-free", "unsweetened", "无糖", "低糖", "không đường"],
    "food.carbonation": ["carbonated", "sparkling", "碳酸", "có ga"],
    "food.milk_fat_content": ["milk fat", "whole milk", "skim milk", "全脂", "脱脂"],
    "food.lactose": ["lactose", "乳糖"],
    "food.live_cultures": ["probiotic", "live culture", "益生菌", "lợi khuẩn"],
    "food.milk_ingredient": ["milk", "牛奶", "sữa", "นม"],
    "food.milk_flavor": ["milk flavor", "milk-flavored", "牛奶味", "hương sữa"],
    "food.oil_type": ["olive oil", "coconut oil", "sesame oil", "橄榄油", "椰子油", "dầu ô liu"],
    "food.pungency": ["spicy", "hot sauce", "辣", "cay", "เผ็ด"],
    "food.sweetener_type": ["stevia", "sucralose", "aspartame", "甜味剂", "chất tạo ngọt"],
    "food.grain_type": ["rice", "wheat", "oat", "糙米", "大米", "gạo", "lúa mì", "ข้าว"],
    "food.preparation_method": ["brew", "brewing", "cook", "冲泡", "烹调", "pha chế", "nấu", "ชง"],
}


def _sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _combined(row):
    specs = row.get("specifications") or ""
    if specs.strip().lower() == "null":
        specs = ""
    return (row.get("product_name") or "") + " " + (row.get("description") or "") + " " + specs


def _find_span(text, pattern):
    low = text.lower()
    if pattern.startswith("re:"):
        m = re.search(pattern[3:], low)
        if not m:
            return None
        i = m.start()
    else:
        i = low.find(pattern.lower())
        if i == -1:
            return None
    start = max(0, i - 15)
    return " ".join(text[start:i + 35].split())


def main():
    manifest_path = os.path.join(BASE, "pilot_cohort_manifest.json")
    with open(manifest_path, encoding="utf-8") as fh:
        cohort_manifest = json.load(fh)
    entries = {}
    for side in ("dev", "eval"):
        for e in cohort_manifest[side]:
            entries[e["product_id"]] = e
    cohort_ids = sorted(entries.keys())
    products = {}
    with open(os.path.join(REPO, "data", "lazada_autopkg_product_data_file_path.csv"), encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["product_id"] in entries:
                products[r["product_id"]] = r
    assert len(products) == len(cohort_ids), (len(products), len(cohort_ids))

    refn = {}
    with open(os.path.join(BASE, "reference_normative.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                refn[row["attribute_id"]] = row

    out_rows = []
    unmatched = []
    brand_spans = []
    for pid in cohort_ids:
        title = (products[pid].get("product_name") or "").strip()
        if title and 3 > len(brand_spans):
            brand_spans.append(title[:40])
    if "food.brand" in refn and cohort_ids:
        row = dict(refn["food.brand"])
        row["evidence_product_ids"] = cohort_ids
        row["observed_spans"] = brand_spans
        out_rows.append(row)

    for attr_id, patterns in PATTERNS.items():
        if attr_id not in refn:
            continue
        ev_ids = []
        spans = []
        for pid in cohort_ids:
            text = _combined(products[pid])
            for pat in patterns:
                span = _find_span(text, pat)
                if span:
                    ev_ids.append(pid)
                    if span not in spans and 3 > len(spans):
                        spans.append(span)
                    break
        if not ev_ids:
            unmatched.append(attr_id)
            continue
        texts = [_combined(products[p]) for p in ev_ids]
        for sp in spans:
            assert any(sp in t for t in texts), (attr_id, sp)
        row = dict(refn[attr_id])
        row["evidence_product_ids"] = ev_ids
        row["observed_spans"] = spans
        out_rows.append(row)

    out_rows.sort(key=lambda r: r["attribute_id"])
    out_path = os.path.join(BASE, "reference_observable.jsonl")
    with open(out_path, "w", encoding="utf-8") as fh:
        for row in out_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    freeze = {
        "annotator": "executor-rule-pass-v1",
        "human_review": "PENDING",
        "method": "keyword observation pass over frozen cohort inputs before any discovery output exists; human double-check pending (B11c)",
        "input_manifest": "pilot_cohort_manifest.json",
        "input_manifest_sha256": _sha256(manifest_path),
        "input_products": len(cohort_ids),
        "entries": len(out_rows),
        "unmatched_attributes": unmatched,
        "output": "reference_observable.jsonl",
        "output_sha256": _sha256(out_path),
    }
    with open(os.path.join(BASE, "reference_observable_freeze.json"), "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("REF-O entries:", len(out_rows))
    print("unmatched:", unmatched)
    print("freeze:", freeze["output_sha256"][:16])


if __name__ == "__main__":
    main()