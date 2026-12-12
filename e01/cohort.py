"""Product family grouping and pilot cohort selection (WP05)."""
import csv
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict

csv.field_size_limit(sys.maxsize)
BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(os.path.dirname(BASE), "AutoPKG")
CATS = [
    "beverage_non_alcoholic",
    "dairy",
    "condiment_sauce",
    "snack_candy",
    "grain_staple",
]
QUOTAS = {c: (5, 11) for c in CATS}
QUOTAS["grain_staple"] = (4, 12)
CAPACITY_RE = re.compile(r"^\d+(ml|g|kg|oz|pack|pcs|l)$")
THAI_RE = re.compile(r"[฀-๿]")
VIET_RE = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯạ-ỹ]")


def _market(product_id):
    return product_id.rsplit(".", 1)[-1] if "." in product_id else ""


def _tokens(row):
    text = (row.get("product_name") or "").lower()
    out = []
    for tok in re.findall(r"\w+", text):
        if len(tok) == 1:
            continue
        if CAPACITY_RE.match(tok):
            continue
        out.append(tok)
    return out


def family_key(row):
    toks = sorted(set(_tokens(row)))[:6]
    if not toks:
        return "singleton:" + (row.get("product_id") or "")
    return "-".join(toks) + "@" + _market(row.get("product_id") or "")


def group_families(rows):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    by_key = defaultdict(list)
    for r in rows:
        by_key[family_key(r)].append(r["product_id"])
        find(r["product_id"])
    for pids in by_key.values():
        for pid in pids[1:]:
            union(pids[0], pid)

    token_of = {r["product_id"]: set(_tokens(r)) for r in rows}
    buckets = defaultdict(list)
    for r in rows:
        toks = sorted(token_of[r["product_id"]])
        if toks:
            buckets[(_market(r["product_id"]), toks[0])].append(r["product_id"])
    for pids in buckets.values():
        for i in range(len(pids)):
            for j in range(i + 1, len(pids)):
                a, b = set(token_of[pids[i]]), set(token_of[pids[j]])
                if not a or not b:
                    continue
                jac = len(a & b) / len(a | b)
                if jac >= 0.8:
                    union(pids[i], pids[j])

    groups = defaultdict(list)
    for r in rows:
        groups[find(r["product_id"])].append(r["product_id"])
    by_id = {r["product_id"]: r for r in rows}
    out = {}
    for pids in groups.values():
        rep = by_id[min(pids)]
        out[family_key(rep)] = sorted(pids)
    return out


def select_cohort(rows, seed=20261212):
    rows = [r for r in rows if r.get("state", "INCLUDE") == "INCLUDE"]
    fams = group_families(rows)
    by_id = {r["product_id"]: r for r in rows}
    fam_by_cat = {c: [] for c in CATS}
    for key, pids in fams.items():
        cat = by_id[pids[0]].get("category") or ""
        if cat in fam_by_cat:
            fam_by_cat[cat].append(sorted(pids))
    rng = random.Random(seed)
    dev, ev = [], []
    counts = {}
    shortages = {}
    for cat in CATS:
        fams_cat = sorted(fam_by_cat[cat], key=lambda ps: ps[0])
        rng.shuffle(fams_cat)
        dq, eq = QUOTAS[cat]
        idx = 0
        d_count = 0
        while dq > d_count and len(fams_cat) > idx:
            fam = fams_cat[idx]
            idx += 1
            dev.extend(fam)
            d_count += len(fam)
        e_count = 0
        while eq > e_count and len(fams_cat) > idx:
            fam = fams_cat[idx]
            idx += 1
            ev.extend(fam)
            e_count += len(fam)
        counts[cat] = {"dev": d_count, "eval": e_count}
        short = {}
        if dq > d_count:
            short["dev_missing"] = dq - d_count
        if eq > e_count:
            short["eval_missing"] = eq - e_count
        if short:
            shortages[cat] = short
    cat_of = {r["product_id"]: r.get("category") or "" for r in rows}
    counts = {}
    shortages = {}
    for cat in CATS:
        d_actual = sum(1 for p in dev if cat_of.get(p) == cat)
        e_actual = sum(1 for p in ev if cat_of.get(p) == cat)
        counts[cat] = {"dev": d_actual, "eval": e_actual}
        dq, eq = QUOTAS[cat]
        short = {}
        if dq > d_actual:
            short["dev_missing"] = dq - d_actual
        if eq > e_actual:
            short["eval_missing"] = eq - e_actual
        if short:
            shortages[cat] = short
    return {
        "seed": seed,
        "dev": sorted(dev),
        "eval": sorted(ev),
        "counts": counts,
        "shortages": shortages,
    }


def _coverage(rows_by_id, pids):
    rows = [rows_by_id[p] for p in pids]
    specs = sum(1 for r in rows
                if (r.get("specifications") or "").strip().lower() not in ("", "null"))
    thai = 0
    viet = 0
    markets = Counter()
    for r in rows:
        text = (r.get("product_name") or "") + " " + (r.get("specifications") or "")
        if THAI_RE.search(text):
            thai += 1
        if len(VIET_RE.findall(text)) >= 2:
            viet += 1
        markets[_market(r.get("product_id") or "")] += 1
    return {
        "n": len(rows),
        "has_specifications_ratio": (specs / len(rows)) if rows else 0.0,
        "variant_unclear": sum(1 for r in rows if r.get("variant_unclear")),
        "markets": dict(markets),
        "thai_char_products": thai,
        "viet_char_products": viet,
    }


def main():
    results = []
    with open(os.path.join(BASE, "food_screening_results.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                results.append(json.loads(line))
    products = {}
    with open(os.path.join(REPO, "data", "lazada_autopkg_product_data_file_path.csv"),
              encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh):
            products[r["product_id"]] = r
    joined = []
    for rec in results:
        if rec.get("state") != "INCLUDE":
            continue
        prod = products.get(rec["product_id"], {})
        joined.append({
            "product_id": rec["product_id"],
            "product_name": prod.get("product_name") or "",
            "specifications": prod.get("specifications") or "",
            "category": rec.get("category") or "",
            "state": "INCLUDE",
            "variant_unclear": bool(rec.get("variant_unclear")),
        })
    sel = select_cohort(joined, seed=20261212)
    by_id = {r["product_id"]: r for r in joined}
    dev_fams = {family_key(by_id[p]) for p in sel["dev"]}
    eval_fams = {family_key(by_id[p]) for p in sel["eval"]}
    assert not (dev_fams & eval_fams), "family leaked across dev/eval"
    manifest = {
        "seed": sel["seed"],
        "quotas": {c: list(QUOTAS[c]) for c in CATS},
        "counts": sel["counts"],
        "shortages": sel["shortages"],
        "coverage": {
            "dev": _coverage(by_id, sel["dev"]),
            "eval": _coverage(by_id, sel["eval"]),
        },
        "dev": [{"product_id": p, "category": by_id[p]["category"],
                 "family_key": family_key(by_id[p])} for p in sel["dev"]],
        "eval": [{"product_id": p, "category": by_id[p]["category"],
                  "family_key": family_key(by_id[p])} for p in sel["eval"]],
    }
    with open(os.path.join(BASE, "pilot_cohort_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    print("counts:", sel["counts"])
    print("shortages:", sel["shortages"])
    print("dev/eval totals:", len(sel["dev"]), len(sel["eval"]))
    if sel["shortages"]:
        print("SHORTAGE_WARNING")


if __name__ == "__main__":
    main()
