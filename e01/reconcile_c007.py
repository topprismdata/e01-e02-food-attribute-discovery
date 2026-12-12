"""C007 reconciliation: dedupe audit, total-fat counterevidence, denom diff."""
import csv
import hashlib
import json
import os
import re
import sys

csv.field_size_limit(sys.maxsize)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e01.build_refo_v2 import compute_eval_units
from e01.finalize_refo import apply_decisions

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(os.path.dirname(BASE), "AutoPKG")

FAT_PATTERNS = [
    re.compile(r"Fat\s*,\s*total[^0-9]{0,25}?\d+(?:\.\d+)?\s*g", re.IGNORECASE),
    re.compile(r"Total\s+Fat[^0-9]{0,25}?\d+(?:\.\d+)?\s*g", re.IGNORECASE),
    re.compile(r"\bFat\s+\d+(?:\.\d+)?\s*g\b", re.IGNORECASE),
]


def dedupe_with_audit(records):
    seen = set()
    deduped = []
    dropped = []
    for r in records:
        key = (r["product_id"], r["attribute_id"], r["source_field"],
               r["span_start"], r["span_end"])
        if key in seen:
            out = dict(r)
            out["_dedupe_key"] = "|".join(str(x) for x in key)
            dropped.append(out)
            continue
        seen.add(key)
        deduped.append(r)
    return deduped, dropped


def find_fat_label_spans(text):
    found = {}
    for pat in FAT_PATTERNS:
        for m in pat.finditer(text or ""):
            found[(m.start(), m.end())] = m.group(0)
    kept = []
    for (s, e), span in sorted(found.items()):
        contained = any(s >= ks and ke >= e and (ks, ke) != (s, e)
                        for ks, ke in found.keys())
        if not contained:
            kept.append((s, e, span))
    return kept


def _sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _load_jsonl(name):
    rows = []
    with open(os.path.join(BASE, name), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _cohort_fields_meta():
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
    return fields_by_pid, meta_by_pid


def _reconstruct_pre_dedupe(records, verdicts, brand_verdicts, fields_by_pid, meta_by_pid):
    pre = []
    for idx, rec in enumerate(records, 1):
        if rec["attribute_id"] == "food.brand":
            continue
        v = verdicts.get(str(idx)) or {}
        dec = v.get("decision")
        if dec == "ACCEPT":
            out = dict(rec)
            out["review_decision"] = "ACCEPTED_GPT_REVIEW"
            pre.append(out)
        elif dec == "RECLASSIFY" and str(v.get("reclassify_to") or "").strip():
            out = dict(rec)
            out["attribute_id"] = str(v["reclassify_to"]).strip()
            out["review_decision"] = "RECLASSIFIED_GPT_REVIEW"
            pre.append(out)
    for pid in sorted(brand_verdicts or {}):
        bv = brand_verdicts[pid]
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
            continue
        meta = meta_by_pid.get(pid) or {}
        pre.append({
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
    return pre


def _eligible_set(units):
    return {(u["product_type_id"], u["canonical_attribute_id"])
            for u in units if u["scoring_eligible"]}


def _diff_rows(transition, prev_units, curr_units, out):
    prev = {(u["product_type_id"], u["canonical_attribute_id"]): u["scoring_eligible"]
            for u in prev_units}
    curr = {(u["product_type_id"], u["canonical_attribute_id"]): u["scoring_eligible"]
            for u in curr_units}
    for key in sorted(set(prev) | set(curr)):
        p = prev.get(key)
        c = curr.get(key)
        if p == c:
            continue
        if p is True and c is not True:
            status = "REMOVED_ELIGIBLE"
        elif c is True and p is not True:
            status = "ADDED_ELIGIBLE"
        else:
            status = "ELIGIBILITY_CHANGED"
        out.append([transition, key[0], key[1], status, p, c])
    return out


def main():
    fields_by_pid, meta_by_pid = _cohort_fields_meta()
    machine = _load_jsonl("reference_observable_evidence.jsonl")
    verdicts = {}
    offset = 0
    for b in range(1, 7):
        part = json.load(open(os.path.join(
            BASE, "batches", f"verdicts_evidence_{b:02d}.json"), encoding="utf-8"))
        for k, v in part.items():
            verdicts[str(offset + int(k))] = v
        offset += len(part)
    assert offset == len(machine), (offset, len(machine))
    brand_verdicts = {}
    for b in (1, 2):
        brand_verdicts.update(json.load(open(os.path.join(
            BASE, "batches", f"verdicts_brand_{b:02d}.json"), encoding="utf-8")))

    pre = _reconstruct_pre_dedupe(machine, verdicts, brand_verdicts,
                                  fields_by_pid, meta_by_pid)
    deduped, dropped = dedupe_with_audit(pre)
    ref_deduped, ref_stats = apply_decisions(machine, verdicts, brand_verdicts,
                                             fields_by_pid, dict(meta_by_pid))
    keyset = lambda rows: {(r["product_id"], r["attribute_id"], r["source_field"],
                            r["span_start"], r["span_end"]) for r in rows}
    assert keyset(deduped) == keyset(ref_deduped), "dedupe reconstruction mismatch"
    print("pre-dedupe records:", len(pre), "dropped duplicates:", len(dropped),
          "deduped:", len(deduped), "ref stats:", ref_stats)
    with open(os.path.join(BASE, "reference_observable_dedupe_audit.jsonl"),
              "w", encoding="utf-8") as fh:
        for r in dropped:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    current_all = _load_jsonl("reference_observable_evidence_final.jsonl")
    current = [r for r in current_all
               if r.get("review_decision") != "ADDED_C007_COUNTEREVIDENCE"]
    existing_keys = {(r["product_id"], r["attribute_id"], r["source_field"],
                      r["span_start"], r["span_end"]) for r in current}
    added = []
    for pid in sorted(fields_by_pid):
        flds = fields_by_pid[pid]
        meta = meta_by_pid.get(pid) or {}
        for fname in ("title", "description", "specifications"):
            for s, e, span in find_fat_label_spans(flds.get(fname) or ""):
                key = (pid, "food.total_fat", fname, s, e)
                if key in existing_keys:
                    continue
                existing_keys.add(key)
                added.append({
                    "product_id": pid,
                    "attribute_id": "food.total_fat",
                    "source_field": fname,
                    "source_span": span,
                    "span_start": s,
                    "span_end": e,
                    "split": meta.get("split") or "",
                    "product_type_id": meta.get("category") or "",
                    "review_decision": "ADDED_C007_COUNTEREVIDENCE",
                    "reviewer_type": "EXECUTOR_RULE_SCAN",
                })
    added_pids = {r["product_id"] for r in added}
    print("total-fate records added:", len(added), "pids:", sorted(added_pids))
    assert "1403154053.SG" in added_pids and "1392788557.PH" in added_pids
    merged = sorted(current + added,
                    key=lambda r: (r["attribute_id"], r["product_id"], r["span_start"]))
    with open(os.path.join(BASE, "reference_observable_evidence_final.jsonl"),
              "w", encoding="utf-8") as fh:
        for r in merged:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    with open(os.path.join(BASE, "reference_observable_human_review.csv"),
              "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product_id", "split", "product_type_id", "attribute_id",
                    "source_field", "source_span", "human_decision", "human_note"])
        for r in merged:
            w.writerow([r["product_id"], r["split"], r["product_type_id"],
                        r["attribute_id"], r["source_field"], r["source_span"], "", ""])

    refn_rows = _load_jsonl("reference_normative.jsonl")
    refn = {r["attribute_id"]: r for r in refn_rows}
    ordered_ids = [r["attribute_id"] for r in refn_rows]

    def entries_for(split_filter):
        entries = []
        for attr_id in ordered_ids:
            subset = [r for r in merged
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

    refn_list = list(refn.values())
    units_curr = compute_eval_units(merged, refn_list)
    units_83 = compute_eval_units(current, refn_list)
    units_71 = compute_eval_units(machine, refn_list)
    denom_curr = len(_eligible_set(units_curr))
    denom_83 = len(_eligible_set(units_83))
    denom_71 = len(_eligible_set(units_71))
    print("denominators 71-stage:", denom_71, "83-stage:", denom_83, "current:", denom_curr)
    diffs = _diff_rows("71_TO_83", units_71, units_83, [])
    diffs = _diff_rows("83_TO_CURRENT", units_83, units_curr, diffs)
    with open(os.path.join(BASE, "reference_observable_eval_units_diff.csv"),
              "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["transition", "product_type_id", "canonical_attribute_id",
                    "status", "prev_eligible", "curr_eligible"])
        w.writerows(diffs)
    print("denominator diff rows:", len(diffs))

    with open(os.path.join(BASE, "reference_observable_eval_units.csv"),
              "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product_type_id", "canonical_attribute_id",
                    "validated_evidence_product_n", "evidence_ids",
                    "scoring_eligible", "exclusion_reason"])
        for u in units_curr:
            w.writerow([u["product_type_id"], u["canonical_attribute_id"],
                        u["validated_evidence_product_n"], u["evidence_ids"],
                        u["scoring_eligible"], u["exclusion_reason"]])

    with open(os.path.join(BASE, "reference_observable_freeze.json"), encoding="utf-8") as fh:
        freeze = json.load(fh)
    matched = {r["attribute_id"] for r in merged}
    unmatched = [a for a in ordered_ids if a not in matched and a != "food.net_content"]
    outputs = dict(freeze.get("outputs") or {})
    for fname in list(files.keys()) + ["reference_observable_evidence_final.jsonl",
                                       "reference_observable_dedupe_audit.jsonl",
                                       "reference_observable_eval_units_diff.csv",
                                       "reference_observable_human_review.csv",
                                       "reference_observable_eval_units.csv"]:
        outputs[fname] = _sha256(os.path.join(BASE, fname))
    freeze.update({
        "entries_all": len(files["reference_observable.jsonl"]),
        "entries_dev": len(files["reference_observable_dev.jsonl"]),
        "entries_eval": len(files["reference_observable_eval.jsonl"]),
        "eval_units_denom": denom_curr,
        "evidence_records_final": len(merged),
        "unmatched_attributes": unmatched,
        "structural_parent_attribute": "food.net_content",
        "previous_provisional_denominator": denom_83,
        "current_provisional_denominator": denom_curr,
        "denominator_chain": {"pre_semantic_machine": denom_71,
                              "post_supplement": denom_83,
                              "post_c007": denom_curr},
        "frozen_denominator": None,
        "evidence_review_status": "LLM_REVIEWED",
        "human_validation_status": "OPEN",
        "metric_scope": "OBSERVABLE_REGISTERED_ATTRIBUTE_COVERAGE",
        "c007_dedupe_dropped": len(dropped),
        "c007_total_fat_added": len(added),
        "outputs": outputs,
    })
    with open(os.path.join(BASE, "reference_observable_freeze.json"), "w", encoding="utf-8") as fh:
        json.dump(freeze, fh, ensure_ascii=False, indent=1)
    print("entries all/dev/eval:", freeze["entries_all"], freeze["entries_dev"],
          freeze["entries_eval"])
    print("unmatched:", unmatched)
    print("closure: entries_all + unmatched + net_content =", 
          freeze["entries_all"] + len(unmatched) + 1, "of 42")


if __name__ == "__main__":
    main()
