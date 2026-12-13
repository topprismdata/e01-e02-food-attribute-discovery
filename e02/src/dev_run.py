"""Real-model DEV runner (GPT round-6 CONDITIONAL GO conditions).

Local-only by construction (provider refuses non-localhost endpoints).
Arms: B/C via run_executor sealing; D is derived as the PUBLISH-tier subset
of C's sealed candidates (gate_tiers) - never a fresh model call.
All outputs are labeled DEV_NOT_FORMAL; scoring uses the REF-O compat
scorer for diagnostics only.
"""
import hashlib
import json
import os
import sys

try:
    from ontology import load_ontology, adapt_ontology
    from ingest import build_snapshot
    from arms_bc import LocalCompatProvider
    from run_arms import run_executor, verify_sealed
    from gate import gate_tiers
    from evaluate import evaluate_facts
    from evaluate_ref_o_compat import evaluate_facts as _compat_unused  # noqa: F401  (entry explicit)
except ImportError:
    from e02.src.ontology import load_ontology, adapt_ontology
    from e02.src.ingest import build_snapshot
    from e02.src.arms_bc import LocalCompatProvider
    from e02.src.run_arms import run_executor, verify_sealed
    from e02.src.gate import gate_tiers
    from e02.src.evaluate import evaluate_facts

_ROOT = __import__("pathlib").Path(__file__).resolve().parents[2]
REFN = str(_ROOT / "e01" / "reference_normative.jsonl")
FREEZE = str(_ROOT / "e01" / "reference_normative_freeze.json")


def _load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def derive_arm_d(out_dir, snapshot, attrs):
    """D = PUBLISH subset of C's sealed candidates; candidate_ids preserved."""
    c_facts = _load_jsonl(os.path.join(out_dir, "arm_c_facts.jsonl"))
    c_evidence = _load_jsonl(os.path.join(out_dir, "arm_c_evidence.jsonl"))
    tiers = gate_tiers(c_facts, c_evidence, snapshot["source_records"],
                       subjects=snapshot["subjects"], attrs=attrs)
    published = tiers["publish"]
    d_path = os.path.join(out_dir, "arm_d_facts.jsonl")
    with open(d_path, "w", encoding="utf-8", newline="\n") as fh:
        for f in published:
            fh.write(json.dumps(f, sort_keys=True, ensure_ascii=False) + "\n")
    manifest = {
        "parent_arm": "C",
        "derived_by": "gate_tiers PUBLISH subset (no new model call)",
        "candidate_ids": [f.get("candidate_id") for f in published],
        "facts": len(published),
        "facts_sha256": _sha(d_path),
        "review": len(tiers["review"]),
        "block": len(tiers["block"]),
    }
    with open(os.path.join(out_dir, "arm_d_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(manifest, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    return manifest


def _load_snapshot(snapshot_dir, limit=None):
    snapshot = {}
    for name in ("products", "source_records", "subjects", "evidence"):
        path = os.path.join(snapshot_dir, name + ".jsonl")
        snapshot[name] = _load_jsonl(path) if os.path.exists(path) else []
    if limit:
        keep = {p["product_id"] for p in snapshot["products"][:limit]}
        snapshot["products"] = [p for p in snapshot["products"] if p["product_id"] in keep]
        for name in ("source_records", "subjects", "evidence"):
            snapshot[name] = [r for r in snapshot[name] if r.get("product_id") in keep]
    return snapshot


def run_dev(snapshot_dir, out_dir, provider, model_label="local", limit=None):
    attrs = adapt_ontology(load_ontology(REFN, FREEZE))
    snapshot = _load_snapshot(snapshot_dir, limit=limit)
    products = snapshot["products"]
    os.makedirs(out_dir, exist_ok=True)
    manifest = run_executor(snapshot, attrs,
                            providers={"B": provider, "C": provider},
                            out_dir=out_dir)
    d_manifest = derive_arm_d(out_dir, snapshot, attrs)
    gold = [json.loads(l) for l in open(
        str(_ROOT / "e01" / "reference_observable_evidence_final.jsonl"),
        encoding="utf-8") if l.strip()]
    scores = {}
    for arm, path in (("B", "arm_b_facts.jsonl"), ("C", "arm_c_facts.jsonl"),
                      ("D", "arm_d_facts.jsonl")):
        facts = _load_jsonl(os.path.join(out_dir, path))
        m = evaluate_facts(facts, gold, attrs)
        scores[arm] = {"tp": m["tp"], "precision": m["precision"],
                       "recall": m["recall"], "f1": m["f1"], "pred": len(facts)}
    report = {
        "label": "DEV_NOT_FORMAL",
        "model": model_label,
        "authorization": "local_only (T02 default); no external transfer",
        "products": len(products),
        "arms": manifest["arms"],
        "sealed_ok": verify_sealed(manifest, out_dir),
        "arm_d": d_manifest,
        "scores_ref_o_compat_diagnostic": scores,
    }
    with open(os.path.join(out_dir, "metrics_dev.json"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(report, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    with open(os.path.join(out_dir, "DEV_REPORT.md"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write("# Real-model DEV report (DEV_NOT_FORMAL)\n\n")
        fh.write("- model: %s\n- products: %d\n- sealed_ok: %s\n\n" % (
            model_label, len(products), report["sealed_ok"]))
        for arm in ("B", "C", "D"):
            s = scores[arm]
            fh.write("- arm %s: TP=%d pred=%d P=%.4f R=%.4f F1=%.4f\n" % (
                arm, s["tp"], s["pred"], s["precision"] or 0, s["recall"] or 0, s["f1"] or 0))
        fh.write("- D derived_from: C publish subset (%d facts), no new model call\n"
                 % d_manifest["facts"])
    return report


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot-dir", default=str(_ROOT / "e02" / "reports" / "snapshot_cohort80"))
    ap.add_argument("--out-dir", default=str(_ROOT / "e02" / "reports" / "dev_model"))
    ap.add_argument("--base-url", default=os.environ.get(
        "E02_LOCAL_MODEL_URL", "http://127.0.0.1:8080/v1"))
    ap.add_argument("--model", default=os.environ.get("E02_LOCAL_MODEL", "local"))
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    provider = LocalCompatProvider(base_url=args.base_url, model=args.model)
    report = run_dev(args.snapshot_dir, args.out_dir, provider,
                     model_label=args.model, limit=args.limit)
    print("sealed_ok=%s arms=%s" % (report["sealed_ok"],
                                    {a: report["scores_ref_o_compat_diagnostic"][a]["f1"]
                                     for a in "BCD"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
