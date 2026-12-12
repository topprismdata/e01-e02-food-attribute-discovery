"""E02-F T22-lite blind review queue: FP/FN tasks with no gold answers and no fabricated times."""
import hashlib

try:
    from ontology import scored_attribute_ids
except ImportError:
    from e02.src.ontology import scored_attribute_ids


def _scored_pairs(rows):
    by_product = {}
    for r in rows:
        if isinstance(r, dict) and r.get("product_id") and r.get("attribute_id"):
            by_product.setdefault(r["product_id"], []).append(r["attribute_id"])
    pairs = set()
    for pid, attrs in by_product.items():
        for aid in scored_attribute_ids(attrs):
            pairs.add((pid, aid))
    return pairs


def build_review_queue(facts, ref_rows, snapshot):
    pred_pairs = _scored_pairs(facts)
    gold_pairs = _scored_pairs(ref_rows)
    texts_by_product = {}
    for rec in snapshot.get("source_records", []):
        texts_by_product.setdefault(rec["product_id"], {})[rec["source_field"]] = rec["raw_text"]
    fact_by_pair = {}
    for f in sorted(facts, key=lambda x: str(x.get("fact_id") or "")):
        fact_by_pair.setdefault((f["product_id"], f["attribute_id"]), f)
    tasks = []
    for pid, aid in sorted(pred_pairs - gold_pairs):
        f = fact_by_pair.get((pid, aid)) or {}
        digest = hashlib.sha256(("FALSE_POSITIVE|%s|%s" % (pid, aid)).encode("utf-8")).hexdigest()[:12]
        tasks.append({
            "task_id": "RQ-" + digest,
            "kind": "FALSE_POSITIVE",
            "product_id": pid,
            "attribute_id": aid,
            "candidate_fact": {
                "fact_id": f.get("fact_id"),
                "raw_value": f.get("raw_value"),
                "normalized_value": f.get("normalized_value"),
                "status": f.get("status"),
            },
            "product_texts": texts_by_product.get(pid, {}),
            "verdict": None,
            "reviewer": None,
            "minutes": None,
        })
    for pid, aid in sorted(gold_pairs - pred_pairs):
        digest = hashlib.sha256(("FALSE_NEGATIVE|%s|%s" % (pid, aid)).encode("utf-8")).hexdigest()[:12]
        tasks.append({
            "task_id": "RQ-" + digest,
            "kind": "FALSE_NEGATIVE",
            "product_id": pid,
            "attribute_id": aid,
            "candidate_fact": None,
            "product_texts": texts_by_product.get(pid, {}),
            "verdict": None,
            "reviewer": None,
            "minutes": None,
        })
    tasks.sort(key=lambda t: (t["product_id"], t["attribute_id"], t["kind"]))
    return tasks
