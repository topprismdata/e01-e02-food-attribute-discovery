"""E02-F demo vertical: snapshot -> Arm A facts -> demo scoring vs REF-O."""
import argparse
import csv
import glob
import hashlib
import json
import os

try:
    from arm_a import extract_facts
    from gate import gate_facts, gate_tiers
    from ontology import adapt_ontology, load_ontology, scored_attribute_ids
    from run_arms import run_executor, verify_sealed
    from evaluate import evaluate_facts
    from review_queue import build_review_queue
    from stats_bootstrap import bootstrap_ci
except ImportError:  # package run as e02.src.demo
    from e02.src.arm_a import extract_facts
    from e02.src.gate import gate_facts, gate_tiers
    from e02.src.ontology import adapt_ontology, load_ontology, scored_attribute_ids
    from e02.src.run_arms import run_executor, verify_sealed
    from e02.src.evaluate import evaluate_facts
    from e02.src.review_queue import build_review_queue
    from e02.src.stats_bootstrap import bootstrap_ci

_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECTS = os.path.dirname(os.path.dirname(_SRC_DIR))
REFN_PATH = os.path.join(_PROJECTS, "e01", "reference_normative.jsonl")
FREEZE_PATH = os.path.join(_PROJECTS, "e01", "reference_normative_freeze.json")


def _scored_pairs(rows):
    by_product = {}
    for r in rows:
        by_product.setdefault(r["product_id"], []).append(r["attribute_id"])
    pairs = set()
    for pid, attrs in by_product.items():
        for aid in scored_attribute_ids(attrs):
            pairs.add((pid, aid))
    return pairs


def score_facts(facts, ref_rows):
    pred = _scored_pairs(facts)
    gold = _scored_pairs(ref_rows)
    tp = len(pred.intersection(gold))
    precision = tp / len(pred) if pred else 0.0
    recall = tp / len(gold) if gold else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    per_attribute = {}
    for aid in sorted({a for _p, a in pred | gold}):
        p_gold = {(p, a) for p, a in gold if a == aid}
        p_pred = {(p, a) for p, a in pred if a == aid}
        p_tp = len(p_pred.intersection(p_gold))
        per_attribute[aid] = {
            "tp": p_tp,
            "pred": len(p_pred),
            "gold": len(p_gold),
            "precision": p_tp / len(p_pred) if p_pred else 0.0,
            "recall": p_tp / len(p_gold) if p_gold else 0.0,
        }
    import re as _re
    from decimal import Decimal as _Decimal

    def _first_number(text):
        m = _re.search(r"\d+(?:\.\d+)?", str(text or ""))
        return _Decimal(m.group(0)) if m else None

    pred_by_pair = {}
    for f in facts:
        pred_by_pair.setdefault((f["product_id"], f["attribute_id"]), []).append(f.get("raw_value"))
    gold_by_pair = {}
    for r in ref_rows:
        gold_by_pair.setdefault((r["product_id"], r["attribute_id"]), []).append(r.get("source_span"))
    value_tp = 0
    for pair in pred.intersection(gold):
        matched = False
        for pv in pred_by_pair.get(pair, []):
            for gv in gold_by_pair.get(pair, []):
                if pv is not None and gv is not None and str(pv) == str(gv):
                    matched = True
                else:
                    pn, gn = _first_number(pv), _first_number(gv)
                    if pn is not None and gn is not None and pn == gn:
                        matched = True
        if matched:
            value_tp += 1
    value_precision = value_tp / len(pred) if pred else 0.0
    value_recall = value_tp / len(gold) if gold else 0.0
    value_f1 = (2 * value_precision * value_recall / (value_precision + value_recall)) if (value_precision + value_recall) > 0 else 0.0
    return {
        "tp": tp,
        "pred_pairs": len(pred),
        "gold_pairs": len(gold),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "value_tp": value_tp,
        "value_precision": value_precision,
        "value_recall": value_recall,
        "value_f1": value_f1,
        "per_attribute": per_attribute,
    }


def _load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _write_jsonl(path, records):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")


KG_NODES_PATH = os.path.join(_PROJECTS, "AutoPKG", "data", "lazada_autopkg_kg_nodes.csv")


def _load_brand_lexicon(path):
    if not os.path.exists(path):
        return None
    brands = set()
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh):
            if row.get("node_type") == "Brand":
                name = str(row.get("node_name") or "").strip()
                if len(name) >= 3:
                    brands.add(name)
    return brands


def run_demo(snapshot_dir, ref_evidence_path, out_dir):
    snapshot = {}
    for name in ("products", "source_records", "subjects", "evidence"):
        path = os.path.join(snapshot_dir, name + ".jsonl")
        snapshot[name] = _load_jsonl(path) if os.path.exists(path) else []
    manifest_path = os.path.join(snapshot_dir, "snapshot_manifest.json")
    snapshot_id = None
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as fh:
            snapshot_id = json.load(fh).get("snapshot_id")
    bundle = load_ontology(REFN_PATH, FREEZE_PATH)
    attrs = adapt_ontology(bundle)
    lexicon = _load_brand_lexicon(KG_NODES_PATH)
    facts, evidence, log = extract_facts(snapshot, attrs, brand_lexicon=lexicon)
    ref_rows = _load_jsonl(ref_evidence_path)
    metrics = score_facts(facts, ref_rows)
    tiers = gate_tiers(facts, evidence, snapshot["source_records"],
                       subjects=snapshot["subjects"], attrs=attrs)
    gated = tiers["publish"]
    rejected = tiers["block"]
    gated_metrics = score_facts(gated, ref_rows)
    metrics["gate"] = {
        "kept": len(gated),
        "rejected": len(rejected),
        "tiers": {"publish": len(tiers["publish"]), "review": len(tiers["review"]),
                  "block": len(tiers["block"])},
        "gated_precision": gated_metrics["precision"],
        "gated_recall": gated_metrics["recall"],
        "gated_f1": gated_metrics["f1"],
        "rejections_sample": rejected[:10],
    }
    metrics["bootstrap"] = bootstrap_ci(_scored_pairs(facts), _scored_pairs(ref_rows))
    metrics["evaluate_asserted"] = evaluate_facts(gated, ref_rows, attrs)
    review_queue = build_review_queue(gated, ref_rows, snapshot)
    metrics["review_queue"] = {
        "total": len(review_queue),
        "false_positive": sum(1 for t in review_queue if t["kind"] == "FALSE_POSITIVE"),
        "false_negative": sum(1 for t in review_queue if t["kind"] == "FALSE_NEGATIVE"),
    }
    metrics["brand_lexicon_size"] = len(lexicon) if lexicon else 0
    metrics["brand_lexicon_missing"] = lexicon is None
    metrics["brand_lexicon_sha256"] = (
        hashlib.sha256(open(KG_NODES_PATH, "rb").read()).hexdigest()
        if lexicon is not None else None)
    snapshot["snapshot_id"] = snapshot_id
    ex_manifest = run_executor(snapshot, attrs, out_dir=os.path.join(out_dir, "executor"),
                               brand_lexicon=lexicon)
    metrics["executor"] = {
        "arms": {a: {"facts": v["facts"], "failures": v["failures"], "outcomes": v["outcomes"]}
                 for a, v in ex_manifest["arms"].items()},
        "sealed_ok": verify_sealed(ex_manifest, os.path.join(out_dir, "executor")),
    }
    metrics["demo_status"] = "DEV_NOT_FORMAL"
    metrics["snapshot_id"] = snapshot_id
    metrics["ruleset_version"] = log["ruleset_version"]
    os.makedirs(out_dir, exist_ok=True)
    _write_jsonl(os.path.join(out_dir, "facts.jsonl"), facts)
    _write_jsonl(os.path.join(out_dir, "evidence_arm_a.jsonl"), evidence)
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(metrics, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    with open(os.path.join(out_dir, "review_queue.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(review_queue, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    lines = [
        "# E02-F Demo Report (DEV_NOT_FORMAL)",
        "",
        "Formal evaluation remains HOLD (REF-N expert review + owner signoff pending). "
        "Demo scoring compares Arm A rule facts against E01 REF-O at (product, attribute) pair level.",
        "",
        "- snapshot_id: %s" % snapshot_id,
        "- ruleset: %s" % log["ruleset_version"],
        "- facts: %d (partial: %d)" % (log["total_facts"], log["partial_count"]),
        "- gate tiers: publish %d review %d block %d (gated P=%.4f R=%.4f F1=%.4f)" % (
            metrics["gate"]["tiers"]["publish"], metrics["gate"]["tiers"]["review"],
            metrics["gate"]["tiers"]["block"],
            metrics["gate"]["gated_precision"], metrics["gate"]["gated_recall"],
            metrics["gate"]["gated_f1"]),
        "- TP=%d pred_pairs=%d gold_pairs=%d" % (metrics["tp"], metrics["pred_pairs"], metrics["gold_pairs"]),
        "- precision=%.4f recall=%.4f F1=%.4f" % (metrics["precision"], metrics["recall"], metrics["f1"]),
        "- value-level: TP=%d P=%.4f R=%.4f F1=%.4f" % (metrics["value_tp"], metrics["value_precision"], metrics["value_recall"], metrics["value_f1"]),
        "- bootstrap CI (1000x product-cluster): P [%.3f, %.3f] R [%.3f, %.3f] F1 [%.3f, %.3f]" % (
            metrics["bootstrap"]["precision_ci"][0], metrics["bootstrap"]["precision_ci"][1],
            metrics["bootstrap"]["recall_ci"][0], metrics["bootstrap"]["recall_ci"][1],
            metrics["bootstrap"]["f1_ci"][0], metrics["bootstrap"]["f1_ci"][1]),
        "- executor sealing: A facts=%d B facts=%d C facts=%d sealed_ok=%s" % (
            metrics["executor"]["arms"]["A"]["facts"], metrics["executor"]["arms"]["B"]["facts"],
            metrics["executor"]["arms"]["C"]["facts"], metrics["executor"]["sealed_ok"]),
        "- review queue (blind): total=%d FP=%d FN=%d (verdict/reviewer/minutes intentionally empty)" % (
            metrics["review_queue"]["total"], metrics["review_queue"]["false_positive"],
            metrics["review_queue"]["false_negative"]),
        "",
        "| attribute | tp | pred | gold | precision | recall |",
        "|---|---|---|---|---|---|",
    ]
    for aid in sorted(metrics["per_attribute"]):
        pa = metrics["per_attribute"][aid]
        lines.append("| %s | %d | %d | %d | %.3f | %.3f |" % (
            aid, pa["tp"], pa["pred"], pa["gold"], pa["precision"], pa["recall"]))
    lines.append("")
    lines.append("## Sample facts")
    lines.append("")
    lines.append("| product | attribute | value | unit | status |")
    lines.append("|---|---|---|---|---|")
    for f in facts[:10]:
        lines.append("| %s | %s | %s | %s | %s |" % (
            f["product_id"], f["attribute_id"], f["normalized_value"],
            f["unit"], f["status"]))
    lines.append("")
    with open(os.path.join(out_dir, "DEMO_REPORT.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    import html as _html
    esc = _html.escape
    LT = chr(60)
    GT = chr(62)

    def _cell(x):
        return LT + "td" + GT + esc(str(x)) + LT + "/td" + GT

    def _row(cells):
        return LT + "tr" + GT + "".join(_cell(c) for c in cells) + LT + "/tr" + GT

    rows_html = "".join(
        _row([aid, pa["tp"], pa["pred"], pa["gold"],
              "%.3f" % pa["precision"], "%.3f" % pa["recall"]])
        for aid, pa in sorted(metrics["per_attribute"].items()))
    sample_html = "".join(
        _row([f["product_id"], f["attribute_id"], f["normalized_value"], f["unit"], f["status"]])
        for f in facts[:10])
    head_row = LT + "tr" + GT + "".join(
        _cell(h) for h in ["attribute", "tp", "pred", "gold", "precision", "recall"]) + LT + "/tr" + GT
    sample_head = LT + "tr" + GT + "".join(
        _cell(h) for h in ["product", "attribute", "value", "unit", "status"]) + LT + "/tr" + GT
    page_parts = [
        LT + "!DOCTYPE html" + GT,
        LT + "html lang=\"zh-CN\"" + GT,
        LT + "head" + GT + LT + "meta charset=\"utf-8\"" + GT + LT + "title" + GT + "E02-F Demo Report" + LT + "/title" + GT + LT + "/head" + GT,
        LT + "body" + GT,
        LT + "h1" + GT + "E02-F Demo Report (DEV_NOT_FORMAL)" + LT + "/h1" + GT,
        LT + "p" + GT + "Formal evaluation HOLD (REF-N expert review + owner signoff pending). Demo scoring vs E01 REF-O at (product, attribute) pair level." + LT + "/p" + GT,
        LT + "p" + GT + "snapshot_id: " + esc(str(snapshot_id)) + " | ruleset: " + esc(log["ruleset_version"]) + " | facts: %d (partial %d)" % (log["total_facts"], log["partial_count"]) + LT + "/p" + GT,
        LT + "p" + GT + "TP=%d pred=%d gold=%d precision=%.4f recall=%.4f F1=%.4f" % (metrics["tp"], metrics["pred_pairs"], metrics["gold_pairs"], metrics["precision"], metrics["recall"], metrics["f1"]) + LT + "/p" + GT,
        LT + "h2" + GT + "Per-attribute metrics" + LT + "/h2" + GT,
        LT + "table border=\"1\"" + GT + head_row + rows_html + LT + "/table" + GT,
        LT + "h2" + GT + "Sample facts" + LT + "/h2" + GT,
        LT + "table border=\"1\"" + GT + sample_head + sample_html + LT + "/table" + GT,
        LT + "/body" + GT + LT + "/html" + GT,
    ]
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(page_parts) + "\n")
    def _sha256(path):
        return hashlib.sha256(open(path, "rb").read()).hexdigest()

    src_dir = os.path.dirname(os.path.abspath(__file__))
    code_files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src_dir, "*.py")))
    input_hashes = {}
    for name in ("products.jsonl", "source_records.jsonl", "subjects.jsonl",
                 "evidence.jsonl", "snapshot_manifest.json"):
        p = os.path.join(snapshot_dir, name)
        if os.path.exists(p):
            input_hashes[name] = _sha256(p)
    input_hashes["ref_evidence:" + os.path.basename(ref_evidence_path)] = _sha256(ref_evidence_path)
    manifest_doc = {
        "demo_status": "DEV_NOT_FORMAL",
        "snapshot_id": snapshot_id,
        "ruleset_version": log["ruleset_version"],
        "ontology_bundle_sha256": bundle["bundle_sha256"],
        "inputs_sha256": input_hashes,
        "code_sha256": {n: _sha256(os.path.join(src_dir, n)) for n in code_files},
        "outputs_sha256": {
            n: _sha256(os.path.join(out_dir, n))
            for n in ("facts.jsonl", "evidence_arm_a.jsonl", "metrics.json",
                      "DEMO_REPORT.md", "index.html")
        },
        "counts": {"facts": len(facts), "evidence": len(evidence),
                   "publish": metrics["gate"]["tiers"]["publish"],
                   "review": metrics["gate"]["tiers"]["review"],
                   "block": metrics["gate"]["tiers"]["block"]},
    }
    with open(os.path.join(out_dir, "run_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(manifest_doc, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    print("demo facts:", len(facts), "evidence:", len(evidence))
    print("metrics: tp=%d pred=%d gold=%d P=%.4f R=%.4f F1=%.4f" % (
        metrics["tp"], metrics["pred_pairs"], metrics["gold_pairs"],
        metrics["precision"], metrics["recall"], metrics["f1"]))
    print("report:", os.path.join(out_dir, "DEMO_REPORT.md"))
    return metrics


def main(argv=None):
    ap = argparse.ArgumentParser(description="E02-F demo vertical runner")
    ap.add_argument("--snapshot-dir", default=os.path.join(_PROJECTS, "e02", "reports", "snapshot_cohort80"))
    ap.add_argument("--ref-evidence", default=os.path.join(_PROJECTS, "e01", "reference_observable_evidence_final.jsonl"))
    ap.add_argument("--out-dir", default=os.path.join(_PROJECTS, "e02", "reports", "demo"))
    args = ap.parse_args(argv)
    run_demo(args.snapshot_dir, args.ref_evidence, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
