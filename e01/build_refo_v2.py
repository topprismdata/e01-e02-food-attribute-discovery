"""Build REF-O v2: E1-gated evidence pass over frozen cohort inputs (WP06 rework).

Temporal independence: built from frozen cohort inputs before any discovery
output exists. Declaration/ingredient/recipe contexts are excluded from
quantitative attributes; brand uses KG brand-name join with explicit states.
Human review remains PENDING in the freeze record.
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
ALLF = ("title", "description", "specifications")
INGREDIENT_CTX = r"(ingredient|配料|thành phần)"


def P(pat, fields=ALLF, req=None, forb=None):
    return (pat, fields, req, forb)


PATTERNS = {
    "food.caffeine_content": [P(r"caffeine[^0-9]{0,25}\d+(\.\d+)?\s*mg"),
                              P(r"咖啡因[^0-9]{0,15}\d+(\.\d+)?\s*(mg|毫克)")],
    "food.caffeine_claim": [P(r"caffeine\s*free"), P(r"decaffeinated"), P(r"无咖啡因")],
    "food.lactose": [P(r"lactose[^0-9]{0,25}\d+(\.\d+)?\s*g\b")],
    "food.lactose_claim": [P(r"lactose\s*free"), P(r"lactose-free"),
                           P(r"无乳糖"), P(r"không lactose")],
    "food.salt_content": [P(r"(salt content|食盐含量|盐含量)[^0-9]{0,25}\d+(\.\d+)?\s*g"),
                          P(r"salt[^0-9]{0,20}\d+(\.\d+)?\s*g\b")],
    "food.sodium": [P(r"sodium[^0-9]{0,25}\d+(\.\d+)?\s*(mg|g)\b"),
                    P(r"钠[^0-9]{0,15}\d+(\.\d+)?\s*(mg|毫克|g)")],
    "food.total_sugars": [P(r"total sugars?[^0-9]{0,25}\d+(\.\d+)?\s*g"),
                          P(r"sugars?\s*[:：]\s*\d+(\.\d+)?\s*g")],
    "food.added_sugars": [P(r"added sugars?[^0-9]{0,25}\d+(\.\d+)?\s*g")],
    "food.total_fat": [P(r"total fat[^0-9]{0,25}\d+(\.\d+)?\s*g")],
    "food.carbohydrate": [P(r"(total carbohydrate|carbohydrate)[^0-9]{0,25}\d+(\.\d+)?\s*g")],
    "food.protein": [P(r"protein[^0-9]{0,25}\d+(\.\d+)?\s*g"),
                     P(r"蛋白质[^0-9]{0,15}\d+")],
    "food.energy": [P(r"(energy|kcal|calories)[^0-9]{0,25}\d+(\.\d+)?\s*(kcal|kj)"),
                    P(r"\d+(\.\d+)?\s*(kcal|kj)\b")],
    "food.milk_fat_content": [P(r"(milk fat|乳脂肪)[^0-9]{0,25}\d+(\.\d+)?\s*(g|%)")],
    "food.serving_size": [P(r"(serving size|per serving)[^0-9]{0,20}\d+(\.\d+)?\s*(g|ml|oz)")],
    "food.net_mass": [P(r"(net weight|net mass|net content|净含量|净重)[^0-9]{0,20}\d+(\.\d+)?\s*(g|kg|oz)"),
                      P(r"\d+(\.\d+)?\s*(g|kg)\s*$", fields=("title",))],
    "food.volume": [P(r"(net volume|volume)[^0-9]{0,20}\d+(\.\d+)?\s*(ml|l)\b"),
                    P(r"\d+(\.\d+)?\s*(ml|l)\s*$", fields=("title",))],
    "food.net_count": [P(r"\d+\s*(pcs|pieces|ct)\b"), P(r"\d+\s*件")],
    "food.fat_claim": [P(r"trans\s*fat\s*free"), P(r"no trans fat"), P(r"low\s*fat"),
                       P(r"fat\s*free"), P(r"无反式脂肪"), P(r"低脂"), P(r"无脂")],
    "food.sugar_claim": [P(r"sugar\s*free", forb=INGREDIENT_CTX),
                         P(r"no added sugar", forb=INGREDIENT_CTX),
                         P(r"unsweetened", forb=INGREDIENT_CTX),
                         P(r"无糖"), P(r"低糖")],
    "food.dietary_claim": [P(r"\bhalal\b"), P(r"\bkosher\b"), P(r"gluten\s*free"),
                           P(r"gluten-free"), P(r"\bvegan\b"), P(r"清真"), P(r"无麸质")],
    "food.ingredients": [P(r"(ingredients?|配料|thành phần)\s*[:：]")],
    "food.allergen_statement": [P(r"(contains|may contain|allergen)[^.\n]{0,40}(milk|soy|wheat|peanut|egg|fish|shellfish|tree nut|gluten|牛奶|大豆|小麦|花生|鸡蛋|鱼|虾|坚果|麸质|sữa|đậu phộng|trứng|cá)")],
    "food.manufacturer": [P(r"manufactured by"), P(r"made by"), P(r"生产商"), P(r"制造商"), P(r"nhà sản xuất")],
    "food.origin_country": [P(r"made in\b"), P(r"product of\b"), P(r"country of origin"),
                            P(r"原产国"), P(r"原产[:：]"), P(r"xuất xứ")],
    "food.storage_conditions": [P(r"store in"), P(r"keep refrigerated"), P(r"refrigerate after"),
                                P(r"storage"), P(r"储存"), P(r"冷藏"), P(r"bảo quản"), P(r"เก็บรักษา")],
    "food.shelf_life": [P(r"(shelf life|best before|expiry|保质期|有效期|hạn sử dụng)[^0-9]{0,25}\d+")],
    "food.flavor": [P(r"flavor"), P(r"flavour"), P(r"口味"), P(r"风味"), P(r"hương vị")],
    "food.milk_flavor": [P(r"milk\s*flavou?r"), P(r"牛奶味"), P(r"hương sữa")],
    "food.milk_ingredient": [P(r"(contains|ingredient|配料|含)[^.\n]{0,30}(milk|牛奶|sữa)"),
                             P(r"milk\s*[:：]")],
    "food.key_ingredient": [P(r"100%\s*[a-z]+", forb=r"(không chứa|does not contain|不含)")],
    "food.oil_type": [P(r"olive oil", forb=INGREDIENT_CTX), P(r"coconut oil", forb=INGREDIENT_CTX),
                      P(r"sesame oil", forb=INGREDIENT_CTX), P(r"橄榄油"), P(r"椰子油")],
    "food.form": [P(r"powder", fields=("title", "description")),
                  P(r"liquid", fields=("title", "description")),
                  P(r"粉末", fields=("title", "description")),
                  P(r"液体", fields=("title", "description")),
                  P(r"form\s*[:：]\s*(powder|liquid|solid)", fields=("specifications",))],
    "food.packaging_type": [P(r"bottle", fields=("title",)), P(r"can\b", fields=("title",)),
                            P(r"jar\b", fields=("title",)), P(r"pouch", fields=("title",)),
                            P(r"瓶装", fields=("title",)), P(r"罐装", fields=("title",)),
                            P(r"盒装", fields=("title",)), P(r"袋装", fields=("title",))],
    "food.grain_type": [P(r"brown rice"), P(r"jasmine rice"), P(r"糙米"), P(r"碎米"),
                        P(r"ข้าว"), P(r"gạo"), P(r"燕麦"), P(r"oatmeal")],
    "food.preparation_method": [P(r"brew"), P(r"brewing"), P(r"冲泡"), P(r"烹调"),
                                P(r"seduh"), P(r"ชง"), P(r"pour over")],
    "food.pungency": [P(r"spicy"), P(r"辣"), P(r"cay"), P(r"เผ็ด")],
    "food.sweetener_type": [P(r"stevia"), P(r"sucralose"), P(r"aspartame"),
                            P(r"甜菊糖"), P(r"甜味剂"), P(r"chất tạo ngọt")],
    "food.live_cultures": [P(r"live cultures?"), P(r"lactobacillus"),
                           P(r"bifidobacterium"), P(r"活菌")],
    "food.carbonation": [P(r"carbonated", fields=("title", "description")),
                         P(r"sparkling", fields=("title", "description")),
                         P(r"碳酸", fields=("title", "description")),
                         P(r"có ga", fields=("title", "description"))],
    "food.total_weight": [P(r"gross weight"), P(r"total weight"), P(r"总重量")],
}


def find_evidence(attr_id, fields):
    for pat, field_names, req, forb in PATTERNS.get(attr_id, []):
        rx = re.compile(pat, re.IGNORECASE)
        for fname in field_names:
            text = fields.get(fname) or ""
            for m in rx.finditer(text):
                before = text[max(0, m.start() - 40):m.start()].lower()
                window = text[max(0, m.start() - 40):m.end()].lower()
                if req and not re.search(req, before, re.IGNORECASE):
                    continue
                if forb and re.search(forb, window, re.IGNORECASE):
                    continue
                return {"field": fname, "span": m.group(0),
                        "start": m.start(), "end": m.end()}
    return None


def find_brand_evidence(title, brand_names):
    text = title or ""
    low = text.lower()
    for name in sorted(brand_names, key=lambda s: len(s), reverse=True):
        n = (name or "").strip().lower()
        if len(n) >= 3 and n in low:
            m = re.search(re.escape(n), text, re.IGNORECASE)
            if m:
                return ("EXPLICIT", m.group(0))
    toks = re.findall(r"\w+", text)
    if len(toks) >= 2:
        return ("INFERRED_PENDING", None)
    return ("UNKNOWN", None)


def _sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _fields_of(prod):
    specs = prod.get("specifications") or ""
    if specs.strip().lower() == "null":
        specs = ""
    return {
        "title": prod.get("product_name") or "",
        "description": prod.get("description") or "",
        "specifications": specs,
    }


def compute_eval_units(records, ref_entries):
    from e01.evaluation import PARENT_MAP
    groups = {}
    for r in records:
        if r.get("split") != "EVAL":
            continue
        key = (r["product_type_id"], r["attribute_id"])
        groups.setdefault(key, set()).add(r["product_id"])
    rows = []
    for (ptype, attr), pids in sorted(groups.items()):
        if attr == "food.net_content":
            eligible = False
            reason = "STRUCTURAL_PARENT_ONLY"
        else:
            eligible = True
            reason = ""
            for child, parent in PARENT_MAP.items():
                if parent == attr and (ptype, child) in groups:
                    eligible = False
                    reason = "PARENT_SUPPRESSED_BY_CHILD"
        rows.append({
            "product_type_id": ptype,
            "canonical_attribute_id": attr,
            "validated_evidence_product_n": len(pids),
            "evidence_ids": ";".join(sorted(pids)),
            "scoring_eligible": eligible,
            "exclusion_reason": reason,
        })
    return rows


def main():
    manifest_path = os.path.join(BASE, "pilot_cohort_manifest.json")
    with open(manifest_path, encoding="utf-8") as fh:
        cohort_manifest = json.load(fh)
    split_of = {}
    cat_of = {}
    for side in ("dev", "eval"):
        for e in cohort_manifest[side]:
            split_of[e["product_id"]] = side.upper()
            cat_of[e["product_id"]] = e["category"]
    cohort_ids = sorted(split_of.keys())

    products = {}
    with open(os.path.join(REPO, "data", "lazada_autopkg_product_data_file_path.csv"),
              encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["product_id"] in split_of:
                products[r["product_id"]] = r
    assert len(products) == len(cohort_ids), (len(products), len(cohort_ids))

    brand_names = set()
    with open(os.path.join(REPO, "data", "lazada_autopkg_kg_nodes.csv"),
              encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh):
            if r.get("node_type") == "Brand":
                brand_names.add((r.get("node_name") or "").strip().lower())

    refn = {}
    ordered_ids = []
    with open(os.path.join(BASE, "reference_normative.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                refn[row["attribute_id"]] = row
                ordered_ids.append(row["attribute_id"])

    hits = {a: [] for a in ordered_ids}
    brand_states = {"EXPLICIT": 0, "INFERRED_PENDING": 0, "UNKNOWN": 0}
    for pid in cohort_ids:
        prod = products[pid]
        flds = _fields_of(prod)
        state, span = find_brand_evidence(flds["title"], brand_names)
        brand_states[state] += 1
        if state == "EXPLICIT" and span:
            m = re.search(re.escape(span), flds["title"], re.IGNORECASE)
            hits["food.brand"].append({
                "product_id": pid, "field": "title", "span": span,
                "start": m.start(), "end": m.end(),
            })
        for attr_id in ordered_ids:
            if attr_id in ("food.brand", "food.net_content"):
                continue
            hit = find_evidence(attr_id, flds)
            if hit:
                hits[attr_id].append({
                    "product_id": pid, "field": hit["field"],
                    "span": hit["span"], "start": hit["start"], "end": hit["end"],
                })

    # Net Content parent: union of child hits.
    parent_hits = []
    seen_parent = set()
    for child in ("food.net_mass", "food.volume", "food.net_count"):
        for h in hits[child]:
            key = (h["product_id"], h["field"], h["start"], h["end"])
            if key in seen_parent:
                continue
            seen_parent.add(key)
            parent_hits.append(dict(h))
    hits["food.net_content"] = parent_hits

    def make_entry(attr_id, subset):
        if not subset:
            return None
        row = dict(refn[attr_id])
        row["evidence_product_ids"] = sorted(set(h["product_id"] for h in subset))
        spans = []
        for h in subset:
            if h["span"] not in spans and 3 > len(spans):
                spans.append(h["span"])
        row["observed_spans"] = spans
        return row

    def build_entries(split_filter):
        entries = []
        for attr_id in ordered_ids:
            subset = [h for h in hits[attr_id]
                      if split_filter is None or split_of[h["product_id"]] == split_filter]
            entry = make_entry(attr_id, subset)
            if entry:
                entries.append(entry)
        return entries

    files = {
        "reference_observable.jsonl": build_entries(None),
        "reference_observable_dev.jsonl": build_entries("DEV"),
        "reference_observable_eval.jsonl": build_entries("EVAL"),
    }
    for fname, entries in files.items():
        with open(os.path.join(BASE, fname), "w", encoding="utf-8") as fh:
            for row in entries:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    records = []
    for attr_id in ordered_ids:
        for h in hits[attr_id]:
            records.append({
                "product_id": h["product_id"],
                "split": split_of[h["product_id"]],
                "product_type_id": cat_of[h["product_id"]],
                "attribute_id": attr_id,
                "source_field": h["field"],
                "source_span": h["span"],
                "span_start": h["start"],
                "span_end": h["end"],
                "review_decision": "E1_CONFIRMED",
                "reason_code": "",
                "reviewer_type": "LLM_RULE_V2",
            })
    records.sort(key=lambda r: (r["attribute_id"], r["product_id"]))
    evidence_path = os.path.join(BASE, "reference_observable_evidence.jsonl")
    with open(evidence_path, "w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    units = compute_eval_units(records, list(refn.values()))
    with open(os.path.join(BASE, "reference_observable_eval_units.csv"),
              "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product_type_id", "canonical_attribute_id",
                    "validated_evidence_product_n", "evidence_ids",
                    "scoring_eligible", "exclusion_reason"])
        for u in units:
            w.writerow([u["product_type_id"], u["canonical_attribute_id"],
                        u["validated_evidence_product_n"], u["evidence_ids"],
                        u["scoring_eligible"], u["exclusion_reason"]])
    matched = {a for a, hs in hits.items() if hs}
    unmatched = [a for a in ordered_ids if a not in matched]
    outputs = {}
    for fname in list(files.keys()) + ["reference_observable_evidence.jsonl",
                                       "reference_observable_eval_units.csv"]:
        outputs[fname] = _sha256(os.path.join(BASE, fname))
    freeze = {
        "annotator": "executor-rule-pass-v2",
        "human_review": "PENDING",
        "method": "E1-gated regex pass over frozen cohort inputs before any discovery output; declaration/ingredient/recipe contexts excluded; brand via KG name join with EXPLICIT/INFERRED_PENDING/UNKNOWN states",
        "input_manifest": "pilot_cohort_manifest.json",
        "input_manifest_sha256": _sha256(manifest_path),
        "input_products": len(cohort_ids),
        "brand_states": brand_states,
        "brand_candidate_evidence_n": len(cohort_ids),
        "brand_validated_evidence_n": brand_states["EXPLICIT"],
        "entries_all": len(files["reference_observable.jsonl"]),
        "entries_dev": len(files["reference_observable_dev.jsonl"]),
        "entries_eval": len(files["reference_observable_eval.jsonl"]),
        "eval_units_denom": sum(1 for u in units if u["scoring_eligible"]),
        "evidence_records": len(records),
        "unmatched_attributes": unmatched,
        "outputs": outputs,
    }
    with open(os.path.join(BASE, "reference_observable_freeze.json"), "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("entries all/dev/eval:", freeze["entries_all"], freeze["entries_dev"], freeze["entries_eval"])
    print("brand states:", brand_states)
    print("unmatched:", unmatched)
    print("evidence records:", len(records))


if __name__ == "__main__":
    main()
