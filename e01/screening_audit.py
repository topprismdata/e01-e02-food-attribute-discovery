"""Stratified human audit sampling and gate computation (WP03)."""
import csv
import json
import math
import os
import random
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
RESULTS_PATH = os.path.join(BASE, "food_screening_results.jsonl")
LABELS_PATH = os.path.join(BASE, "audit_labels.csv")
STATS_PATH = os.path.join(BASE, "screening_audit_stats.json")
AUDIT_PATH = os.path.join(BASE, "screening_audit.csv")
STRATA_QUOTAS = {"llm_kept": 150, "llm_rejected": 100, "rule_excluded": 50, "not_hit": 100}
STATES = {"INCLUDE", "EXCLUDE", "UNCERTAIN"}


def wilson_lower(errors, n):
    if n == 0:
        return 0.0
    p = 1.0 - errors / n
    z = 1.95996398454
    denom = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / denom


def _stratum_of(rec):
    if rec.get("frame") == "rule_excluded":
        return "rule_excluded"
    if rec.get("frame") == "not_hit":
        return "not_hit"
    if rec.get("frame") == "candidate" and rec.get("state") == "INCLUDE":
        return "llm_kept"
    if rec.get("frame") == "candidate" and rec.get("state") == "EXCLUDE":
        return "llm_rejected"
    return None


def draw_audit_sample(results, seed=20261212):
    by_stratum = {k: [] for k in STRATA_QUOTAS}
    for rec in results:
        s = _stratum_of(rec)
        if s:
            by_stratum[s].append(rec["product_id"])
    rng = random.Random(seed)
    out = {}
    for name, quota in STRATA_QUOTAS.items():
        pool = sorted(by_stratum[name])
        take = min(quota, len(pool))
        out[name] = rng.sample(pool, take) if take > 0 else []
    return out


def precision_gate(labels):
    kept = [r for r in labels if r.get("stratum") == "llm_kept"]
    errors = 0
    incomplete = False
    for r in kept:
        final = (r.get("adjudicated_state") or r.get("human_state") or "").strip()
        if not final:
            incomplete = True
        elif final != "INCLUDE":
            errors += 1
    n = len(kept)
    if incomplete or n == 0:
        return {
            "kept_n": n,
            "kept_errors": errors,
            "precision_point": None,
            "wilson_lower": None,
            "passed": False,
        }
    point = 1.0 - errors / n
    lower = wilson_lower(errors, n)
    return {
        "kept_n": n,
        "kept_errors": errors,
        "precision_point": point,
        "wilson_lower": lower,
        "passed": bool(point >= 0.95 and lower >= 0.90),
    }


def _load_results():
    rows = []
    with open(RESULTS_PATH, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _load_labels():
    with open(LABELS_PATH, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


THAI_RE = re.compile(r"[฀-๿]")
VIET_RE = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯạ-ỹ]")


def draw_script_supplement(rows, seed=20261212):
    rng = random.Random(seed)
    thai_pool = sorted(r["product_id"] for r in rows
                       if r.get("frame") == "not_hit"
                       and THAI_RE.search(r.get("title") or ""))
    viet_pool = sorted(r["product_id"] for r in rows
                       if r.get("frame") == "not_hit"
                       and len(VIET_RE.findall(r.get("title") or "")) >= 2)
    return {
        "not_hit_thai": rng.sample(thai_pool, min(50, len(thai_pool))),
        "not_hit_viet": rng.sample(viet_pool, min(50, len(viet_pool))),
    }


def cmd_draw_supplement():
    results = _load_results()
    by_id = {r["product_id"]: r for r in results}
    rows = []
    prod_path = os.path.join(os.path.dirname(BASE), "AutoPKG", "data",
                             "lazada_autopkg_product_data_file_path.csv")
    with open(prod_path, encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh):
            rec = by_id.get(r["product_id"])
            if rec and rec.get("frame") == "not_hit":
                rows.append({"product_id": r["product_id"], "frame": "not_hit",
                             "title": r.get("product_name") or ""})
    drawn = draw_script_supplement(rows, seed=20261212)
    path = os.path.join(BASE, "audit_labels_supplement.csv")
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product_id", "stratum", "human_state", "second_state",
                    "adjudicated_state", "annotator_id", "second_annotator_id",
                    "minutes", "note"])
        for stratum in ("not_hit_thai", "not_hit_viet"):
            for pid in drawn[stratum]:
                w.writerow([pid, stratum, "", "", "", "", "", "", ""])
    print("not_hit_thai:", len(drawn["not_hit_thai"]), "not_hit_viet:", len(drawn["not_hit_viet"]))
    print("template:", path)


def cmd_draw():
    results = _load_results()
    drawn = draw_audit_sample(results, seed=20261212)
    with open(LABELS_PATH, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product_id", "stratum", "human_state", "second_state",
                    "adjudicated_state", "annotator_id", "second_annotator_id",
                    "minutes", "note"])
        for stratum in ["llm_kept", "llm_rejected", "rule_excluded", "not_hit"]:
            for pid in drawn[stratum]:
                w.writerow([pid, stratum, "", "", "", "", "", "", ""])
    for name in STRATA_QUOTAS:
        print(name, len(drawn[name]), "quota", STRATA_QUOTAS[name])
    print("template:", LABELS_PATH)


def validate_labels(labels):
    errors = []
    if len(labels) != 400:
        errors.append(f"label rows {len(labels)} != 400 planned")
    second = 0
    for r in labels:
        hs = (r.get("human_state") or "").strip()
        ss = (r.get("second_state") or "").strip()
        adj = (r.get("adjudicated_state") or "").strip()
        if hs not in STATES:
            errors.append(f"{r.get('product_id')}: bad human_state {hs!r}")
        if not (r.get("minutes") or "").strip():
            errors.append(f"{r.get('product_id')}: missing minutes")
        if ss:
            second += 1
            if ss not in STATES:
                errors.append(f"{r.get('product_id')}: bad second_state {ss!r}")
            if ss != hs and adj not in STATES:
                errors.append(f"{r.get('product_id')}: disagreement without adjudication")
    if 80 > second:
        errors.append(f"double-annotated rows {second} below 80")
    return errors


def cmd_validate_labels():
    labels = _load_labels()
    errors = validate_labels(labels)
    if errors:
        print("FAIL")
        for e in errors[:20]:
            print(" -", e)
        return 1
    print("PASS labels complete:", len(labels))
    return 0


def build_audit_rows(labels, results_by_id):
    rows = []
    for r in labels:
        rec = results_by_id.get(r.get("product_id")) or {}
        final = (r.get("adjudicated_state") or r.get("human_state") or "").strip()
        rows.append({
            "product_id": r.get("product_id") or "",
            "stratum": r.get("stratum") or "",
            "screening_state": rec.get("state") or "",
            "category": rec.get("category") or "",
            "screening_reason": rec.get("reason") or "",
            "human_state": r.get("human_state") or "",
            "second_state": r.get("second_state") or "",
            "adjudicated_state": r.get("adjudicated_state") or "",
            "final_state": final,
            "annotator_id": r.get("annotator_id") or "",
            "second_annotator_id": r.get("second_annotator_id") or "",
            "minutes": r.get("minutes") or "",
            "note": r.get("note") or "",
        })
    return rows


def cmd_gate():
    labels = _load_labels()
    errors = validate_labels(labels)
    gate = precision_gate(labels)
    results = {r["product_id"]: r for r in _load_results()}
    strata_stats = {}
    for stratum in STRATA_QUOTAS:
        rows = [r for r in labels if r.get("stratum") == stratum]
        wrong = 0
        for r in rows:
            final = (r.get("adjudicated_state") or r.get("human_state") or "").strip()
            if stratum == "llm_kept" and final and final != "INCLUDE":
                wrong += 1
            elif stratum == "llm_rejected" and final == "INCLUDE":
                wrong += 1
            elif stratum == "rule_excluded" and final == "INCLUDE":
                wrong += 1
            elif stratum == "not_hit" and final == "INCLUDE":
                wrong += 1
        strata_stats[stratum] = {"n": len(rows), "errors": wrong}
    stats = {
        "status": "INCOMPLETE_LABELS" if errors else "READY",
        "label_errors": errors[:50],
        "kept_n": gate["kept_n"],
        "kept_errors": gate["kept_errors"],
        "precision_point": gate["precision_point"],
        "wilson_lower": gate["wilson_lower"],
        "passed": bool(gate["passed"] and not errors),
        "strata": strata_stats,
    }
    audit_rows = build_audit_rows(labels, results)
    with open(AUDIT_PATH, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["product_id", "stratum", "screening_state", "category",
                    "screening_reason", "human_state", "second_state",
                    "adjudicated_state", "final_state", "annotator_id",
                    "second_annotator_id", "minutes", "note"])
        for row in audit_rows:
            w.writerow([row["product_id"], row["stratum"], row["screening_state"],
                        row["category"], row["screening_reason"], row["human_state"],
                        row["second_state"], row["adjudicated_state"], row["final_state"],
                        row["annotator_id"], row["second_annotator_id"], row["minutes"], row["note"]])
    with open(STATS_PATH, "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=1)
    print("gate:", {k: stats[k] for k in ("status", "kept_n", "precision_point", "wilson_lower", "passed")})
    return 0 if stats["passed"] else 1


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "draw"
    if cmd == "draw":
        cmd_draw()
    elif cmd == "validate-labels":
        raise SystemExit(cmd_validate_labels())
    elif cmd == "gate":
        raise SystemExit(cmd_gate())
    elif cmd == "draw-supplement":
        cmd_draw_supplement()
    else:
        print("usage: screening_audit draw|validate-labels|gate")
        raise SystemExit(2)


if __name__ == "__main__":
    main()