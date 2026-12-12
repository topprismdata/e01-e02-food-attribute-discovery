"""Apply GPT semantic-confirmation verdicts to REF-O v2 evidence records."""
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


def apply_decisions(records, verdicts, brand_verdicts, fields_by_pid, meta_by_pid=None):
    meta_by_pid = meta_by_pid or {}
    for rec in records:
        pid = rec["product_id"]
        if pid not in meta_by_pid:
            meta_by_pid[pid] = {
                "split": rec.get("split") or "",
                "category": rec.get("product_type_id") or "",
            }
    final = []
    stats = {"accept": 0, "reject": 0, "reclassify": 0,
             "brand_explicit": 0, "brand_span_not_found": 0}
    for idx, rec in enumerate(records, 1):
        if rec["attribute_id"] == "food.brand":
            continue
        v = verdicts.get(str(idx)) or {}
        dec = v.get("decision")
        if dec == "ACCEPT":
            out = dict(rec)
            out["review_decision"] = "ACCEPTED_GPT_REVIEW"
            final.append(out)
            stats["accept"] += 1
        elif dec == "RECLASSIFY" and str(v.get("reclassify_to") or "").strip():
            out = dict(rec)
            out["attribute_id"] = str(v["reclassify_to"]).strip()
            out["review_decision"] = "RECLASSIFIED_GPT_REVIEW"
            final.append(out)
            stats["reclassify"] += 1
        else:
            stats["reject"] += 1
    for pid, bv in (brand_verdicts or {}).items():
        if not isinstance(bv, dict) or bv.get("state") != "EXPLICIT":
            continue
        span_want = str(bv.get("span") or bv.get("brand") or "").strip()
        if not span_want:
            continue
        flds = fields_by_pid.get(pid) or {}
        found = None
        for fname in ("title", "description", "specifications"):
            text = flds.get(fname) or ""
            m = re.search(re.escape(span_want), text, re.IGNORECASE)
            if m:
                found = (fname, text[m.start():m.end()], m.start(), m.end())
                break
        if not found:
            stats["brand_span_not_found"] += 1
            continue
        meta = meta_by_pid.get(pid) or {}
        final.append({
            "product_id": pid,
            "attribute_id": "food.brand",
            "source_field": found[0],
            "source_span": found[1],
            "span_start": found[2],
            "span_end": found[3],
            "split": meta.get("split") or "",
            "product_type_id": meta.get("category") or "",
            "review_decision": "ACCEPTED_GPT_INDEPENDENT_BRAND",
            "reviewer_type": "LLM_GPT",
        })
        stats["brand_explicit"] += 1
    seen = set()
    deduped = []
    for r in final:
        key = (r["product_id"], r["attribute_id"], r["source_field"],
               r["span_start"], r["span_end"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(r)
    deduped.sort(key=lambda r: (r["attribute_id"], r["product_id"], r["span_start"]))
    return deduped, stats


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
    records = _load_jsonl("reference_observable_evidence.jsonl")
    verdicts = {}
    offset = 0
    for b in range(1, 7):
        part = json.load(open(os.path.join(BASE, "batches",
                                            f"verdicts_evidence_{b:02d}.json"),
                              encoding="utf-8"))
        for k, v in part.items():
            verdicts[str(offset + int(k))] = v
        offset += len(part)
    assert offset == len(records), (offset, len(records))

    brand_verdicts = {}
    for b in (1, 2):
        brand_verdicts.update(json.load(open(
            os.path.join(BASE, "batches", f"verdicts_brand_{b:02d}.json"),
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
                fields_by_pid[r["product_id"]] = {
                    "title": r.get("product_name") or "",
                    "description": r.get("description") or "",
                    "specifications": r.get("specifications") or "",
                }

    final, stats = apply_decisions(records, verdicts, brand_verdicts,
                                   fields_by_pid, meta_by_pid)

    decisions = []
    for idx, rec in enumerate(records, 1):
        if rec["attribute_id"] == "food.brand":
            bv = brand_verdicts.get(rec["product_id"]) or {}
            decisions.append({
                "product_id": rec["product_id"],
                "original_attribute_id": "food.brand",
                "applied_decision": "REPLACED_BY_INDEPENDENT_BRAND",
                "independent_brand_state": bv.get("state") or "",
            })
            continue
        v = verdicts.get(str(idx)) or {}
        dec = v.get("decision") or ""
        applied = dec
        final_attr = rec["attribute_id"]
        if dec == "RECLASSIFY":
            final_attr = str(v.get("reclassify_to") or "").strip()
            if not final_attr:
                applied = "REJECT"
        decisions.append({
            "product_id": rec["product_id"],
            "original_attribute_id": rec["attribute_id"],
            "applied_decision": applied,
            "final_attribute_id": final_attr if applied in ("ACCEPT", "RECLASSIFY") else "",
            "reason": str(v.get("reason") or "")[:200],
        })

    refn_rows = _load_jsonl("reference_normative.jsonl")
    refn = {r["attribute_id"]: r for r in refn_rows}
    shutil.copyfile(os.path.join(BASE, "reference_observable.jsonl"),
                    os.path.join(BASE, "reference_observable_v2machine.jsonl"))

    def entries_for(split_filter):
        entries = []
        for attr_id in refn:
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

    with open(os.path.join(BASE, "reference_observable_evidence_final.jsonl"),
              "w", encoding="utf-8") as fh:
        for r in final:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "reference_observable_review_decisions.jsonl"),
              "w", encoding="utf-8") as fh:
        for d in decisions:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")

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

    from collections import Counter
    brand_states = Counter(v.get("state") or "" for v in brand_verdicts.values())
    matched = {r["attribute_id"] for r in final}
    unmatched = [a for a in refn if a not in matched and a != "food.net_content"]
    outputs = {}
    for fname in list(files.keys()) + ["reference_observable_evidence_final.jsonl",
                                       "reference_observable_review_decisions.jsonl",
                                       "reference_observable_eval_units.csv"]:
        outputs[fname] = _sha256(os.path.join(BASE, fname))
    freeze = {
        "annotator": "gpt-semantic-review (LLM, owner-directed substitution)",
        "human_review": "PENDING",
        "method": "GPT semantic confirmation of 295 machine candidate records (accept/reject/reclassify) + independent brand verdicts on all 80; human semantic confirmation still pending (R003-04c)",
        "input_manifest_sha256": _sha256(os.path.join(BASE, "pilot_cohort_manifest.json")),
        "input_products": len(meta_by_pid),
        "brand_states_gpt": dict(brand_states),
        "decision_counts": stats,
        "entries_all": len(files["reference_observable.jsonl"]),
        "entries_dev": len(files["reference_observable_dev.jsonl"]),
        "entries_eval": len(files["reference_observable_eval.jsonl"]),
        "eval_units_denom": sum(1 for u in units if u["scoring_eligible"]),
        "evidence_records_final": len(final),
        "unmatched_attributes": unmatched,
        "outputs": outputs,
    }
    with open(os.path.join(BASE, "reference_observable_freeze.json"), "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("decision stats:", stats)
    print("entries all/dev/eval:", freeze["entries_all"], freeze["entries_dev"], freeze["entries_eval"])
    print("eval denominator:", freeze["eval_units_denom"])
    print("unmatched:", unmatched)
    print("final evidence records:", len(final))


if __name__ == "__main__":
    main()
