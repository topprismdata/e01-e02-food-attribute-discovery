"""Merge GPT zero-match and eval-open supplement evidence into final REF-O."""
import csv
import hashlib
import json
import os
import re
import shutil
import sys

csv.field_size_limit(sys.maxsize)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e01.build_refo_v2 import compute_eval_units

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(os.path.dirname(BASE), "AutoPKG")


def merge_supplements(records, zeromatch, evalopen, fields_by_pid, meta_by_pid):
    final = [dict(r) for r in records]
    existing = {(r["product_id"], r["attribute_id"]) for r in final}
    stats = {"zeromatch_added": 0, "zeromatch_dup_skipped": 0,
             "open_added": 0, "open_dup_skipped": 0, "span_not_found": 0}

    def locate(pid, span):
        flds = fields_by_pid.get(pid) or {}
        for fname in ("title", "description", "specifications"):
            text = flds.get(fname) or ""
            m = re.search(re.escape(span), text, re.IGNORECASE)
            if m:
                return (fname, text[m.start():m.end()], m.start(), m.end())
        return None

    def add(pid, attr, span, decision):
        if (pid, attr) in existing:
            return "dup"
        loc = locate(pid, span)
        if not loc:
            stats["span_not_found"] += 1
            return "notfound"
        meta = meta_by_pid.get(pid) or {}
        final.append({
            "product_id": pid,
            "attribute_id": attr,
            "source_field": loc[0],
            "source_span": loc[1],
            "span_start": loc[2],
            "span_end": loc[3],
            "split": meta.get("split") or "",
            "product_type_id": meta.get("category") or "",
            "review_decision": decision,
            "reviewer_type": "LLM_GPT",
        })
        existing.add((pid, attr))
        return "added"

    for attr in sorted(zeromatch or {}):
        for pid in sorted(zeromatch[attr] or {}):
            res = add(pid, attr, zeromatch[attr][pid], "ADDED_GPT_ZEROMATCH_TITLE")
            if res == "added":
                stats["zeromatch_added"] += 1
            elif res == "dup":
                stats["zeromatch_dup_skipped"] += 1
    for pid in sorted(evalopen or {}):
        for attr in sorted(evalopen[pid] or {}):
            res = add(pid, attr, evalopen[pid][attr], "ADDED_GPT_OPEN_EVAL")
            if res == "added":
                stats["open_added"] += 1
            elif res == "dup":
                stats["open_dup_skipped"] += 1
    final.sort(key=lambda r: (r["attribute_id"], r["product_id"], r["span_start"]))
    return final, stats


def _sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _load_jsonl(name):
    rows = []
    with open(os.path.join(BASE, name), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main():
    records = _load_jsonl("reference_observable_evidence_final.jsonl")
    shutil.copyfile(os.path.join(BASE, "reference_observable_evidence_final.jsonl"),
                    os.path.join(BASE, "reference_observable_evidence_final_v2.jsonl"))
    zeromatch = json.load(open(os.path.join(BASE, "batches", "verdicts_zeromatch.json"),
                               encoding="utf-8"))
    evalopen = {}
    for b in (1, 2):
        evalopen.update(json.load(open(
            os.path.join(BASE, "batches", f"verdicts_evalopen_{b:02d}.json"),
            encoding="utf-8")))

    with open(os.path.join(BASE, "pilot_cohort_manifest.json"), encoding="utf-8") as fh:
        cohort = json.load(fh)
    meta_by_pid = {}
    for side in ("dev", "eval"):
        for e in cohort[side]:
            meta_by_pid[e["product_id"]] = {"split": side.upper(),
                                            "category": e["category"]}
    fields_by_pid = {}
    with open(os.path.join(REPO, "data", "lazada_autopkg_product_data_file_path.csv"),
              encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["product_id"] in meta_by_pid:
                specs = r.get("specifications") or ""
                if specs.strip().lower() == "null":
                    specs = ""
                fields_by_pid[r["product_id"]] = {
                    "title": r.get("product_name") or "",
                    "description": r.get("description") or "",
                    "specifications": specs,
                }

    final, stats = merge_supplements(records, zeromatch, evalopen,
                                     fields_by_pid, meta_by_pid)
    added = [r for r in final if str(r.get("review_decision") or "").startswith("ADDED_")]
    with open(os.path.join(BASE, "reference_observable_evidence_final.jsonl"),
              "w", encoding="utf-8") as fh:
        for r in final:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "reference_observable_supplement_decisions.jsonl"),
              "w", encoding="utf-8") as fh:
        for r in added:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    refn_rows = _load_jsonl("reference_normative.jsonl")
    refn = {r["attribute_id"]: r for r in refn_rows}
    ordered_ids = [r["attribute_id"] for r in refn_rows]

    def entries_for(split_filter):
        entries = []
        for attr_id in ordered_ids:
            subset = [r for r in final
                      if r["attribute_id"] == attr_id
                      and (split_filter is None or r["split"] == split_filter)]
            if not subset:
                continue
            row = dict(refn[attr_id])
            row["evidence_product_ids"] = sorted(set(r["product_id"] for r in subset))
            spans = []
            for r in subset:
                if r["source_span"] not in spans and 3 > len(spans):
                    spans.append(r["source_span"])
            row["observed_spans"] = spans
            entries.append(row)
        return entries

    files = {
        "reference_observable.jsonl": entries_for(None),
        "reference_observable_dev.jsonl": entries_for("DEV"),
        "reference_observable_eval.jsonl": entries_for("EVAL"),
    }
    for fname, entries in files.items():
        with open(os.path.join(BASE, fname), "w", encoding="utf-8") as fh:
            for row in entries:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    units = compute_eval_units(final, list(refn.values()))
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

    with open(os.path.join(BASE, "reference_observable_freeze.json"), encoding="utf-8") as fh:
        freeze = json.load(fh)
    matched = {r["attribute_id"] for r in final}
    outputs = {}
    for fname in list(files.keys()) + ["reference_observable_evidence_final.jsonl",
                                       "reference_observable_review_decisions.jsonl",
                                       "reference_observable_supplement_decisions.jsonl",
                                       "reference_observable_eval_units.csv"]:
        outputs[fname] = _sha256(os.path.join(BASE, fname))
    freeze.update({
        "method": "GPT semantic confirmation of 295 machine candidates + independent brand verdicts + zero-match title check + eval open supplement, merged; human semantic confirmation still pending (R003-04c0)",
        "entries_all": len(files["reference_observable.jsonl"]),
        "entries_dev": len(files["reference_observable_dev.jsonl"]),
        "entries_eval": len(files["reference_observable_eval.jsonl"]),
        "eval_units_denom": sum(1 for u in units if u["scoring_eligible"]),
        "evidence_records_final": len(final),
        "supplement_stats": stats,
        "unmatched_attributes": [a for a in ordered_ids
                                  if a not in matched and a != "food.net_content"],
        "outputs": outputs,
    })
    freeze["method"] = freeze["method"].replace("R003-04c0", "R003-04c")
    with open(os.path.join(BASE, "reference_observable_freeze.json"), "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("supplement stats:", stats)
    print("entries all/dev/eval:", freeze["entries_all"], freeze["entries_dev"], freeze["entries_eval"])
    print("eval denominator:", freeze["eval_units_denom"])
    print("unmatched:", freeze["unmatched_attributes"])
    print("final evidence records:", len(final))


if __name__ == "__main__":
    main()
