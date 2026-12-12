"""Screening protocol validation (WP02); WP03 extends this module."""
import json
import os

EXPECTED_CATEGORIES = {
    "beverage_non_alcoholic",
    "dairy",
    "condiment_sauce",
    "snack_candy",
    "grain_staple",
}
EXPECTED_STATES = {"INCLUDE", "EXCLUDE", "UNCERTAIN"}
OUTPUT_FIELDS = [
    "product_id",
    "category",
    "state",
    "reason",
    "evidence_span",
    "food_identity_uncertain",
    "variant_unclear",
]
KEYWORD_LANGS = ["en", "vi", "th", "id_ms", "zh"]
EXCLUSION_GROUPS = ["equipment", "pet", "alcohol", "supplement"]
LLM_B10A_FIELDS = [
    "model",
    "prompt_version",
    "temperature",
    "batch_size",
    "max_retries",
    "abstain_rule",
]


def validate_protocol(path):
    errors = []
    if not os.path.exists(path):
        return [f"missing protocol file: {path}"]
    try:
        with open(path, encoding="utf-8") as fh:
            p = json.load(fh)
    except Exception as exc:
        return [f"invalid json: {exc}"]

    cats = p.get("target_categories") or {}
    if set(cats.keys()) != EXPECTED_CATEGORIES:
        errors.append(f"target_categories mismatch: {sorted(cats.keys())}")

    states = set(p.get("states") or [])
    if states != EXPECTED_STATES:
        errors.append(f"states mismatch: {sorted(states)}")

    fields = p.get("output_fields") or []
    for f in OUTPUT_FIELDS:
        if f not in fields:
            errors.append(f"missing output field: {f}")

    kw = p.get("keyword_lists") or {}
    for lang in KEYWORD_LANGS:
        if not kw.get(lang):
            errors.append(f"empty keyword list: {lang}")

    excl = p.get("exclusion_lists") or {}
    for group in EXCLUSION_GROUPS:
        if not excl.get(group):
            errors.append(f"empty exclusion list: {group}")

    llm = p.get("llm_b10a")
    if not isinstance(llm, dict):
        errors.append("missing llm_b10a object")
    else:
        for f in LLM_B10A_FIELDS:
            if f not in llm:
                errors.append(f"missing llm_b10a field: {f}")

    audit = p.get("audit") or {}
    if audit.get("seed") != 20261212:
        errors.append(f"audit seed mismatch: {audit.get('seed')}")
    strata = audit.get("strata") or {}
    if sum(strata.values()) != 400:
        errors.append(f"audit strata sum mismatch: {sum(strata.values())}")
    return errors


import csv as _csv
import json as _json
import re as _re
import sys as _sys

_csv.field_size_limit(_sys.maxsize)
_BASE = os.path.dirname(os.path.abspath(__file__))
_PROTOCOL_PATH = os.path.join(_BASE, "screening_protocol.json")
_PRODUCTS_CSV = os.path.join(
    os.path.dirname(_BASE), "AutoPKG", "data",
    "lazada_autopkg_product_data_url.csv")
_VARIANT_WORDS = [
    "strawberry", "chocolate", "vanilla", "mango", "lemon",
    "assorted", "combo", "variation", "flavor", "flavour",
]
_STATES = ("INCLUDE", "EXCLUDE", "UNCERTAIN")


def _text_of(row):
    name = row.get("product_name") or ""
    specs = row.get("specifications") or ""
    if specs.strip().lower() == "null":
        specs = ""
    return name + " " + specs


def _variant_unclear(row):
    t = _text_of(row).lower()
    hits = sum(1 for w in _VARIANT_WORDS if w in t)
    return hits >= 2 or "variation3" in t


def classify_rule(row, protocol):
    text = _text_of(row).lower()
    base = {
        "product_id": (row.get("product_id") or "").strip(),
        "category": "",
        "food_identity_uncertain": False,
        "variant_unclear": _variant_unclear(row),
    }
    excl = protocol.get("exclusion_lists") or {}
    for group in EXCLUSION_GROUPS:
        for term in excl.get(group) or []:
            if term.lower() in text:
                out = dict(base)
                out["frame"] = "rule_excluded"
                out["state"] = "EXCLUDE"
                out["category"] = "equipment" if group == "equipment" else group + "_retained"
                out["reason"] = group
                out["evidence_span"] = term
                return out
    kw = protocol.get("keyword_lists") or {}
    for lang in KEYWORD_LANGS:
        for term in kw.get(lang) or []:
            if term.lower() in text:
                out = dict(base)
                out["frame"] = "candidate"
                out["state"] = "UNCERTAIN"
                out["reason"] = "keyword:" + term
                out["evidence_span"] = term
                return out
    out = dict(base)
    out["frame"] = "not_hit"
    out["state"] = "EXCLUDE"
    out["reason"] = "keyword_miss"
    out["evidence_span"] = ""
    return out


def parse_llm_verdict(text):
    try:
        obj = _json.loads(text)
    except Exception:
        return {"state": "UNCERTAIN", "reason": "malformed"}
    if not isinstance(obj, dict) or obj.get("state") not in _STATES:
        return {"state": "UNCERTAIN", "reason": "malformed"}
    return obj


def apply_verdict(rec, verdict):
    out = dict(rec)
    if not isinstance(verdict, dict) or verdict.get("state") not in _STATES:
        out["state"] = "UNCERTAIN"
        out["reason"] = "malformed"
        return out
    cat = verdict.get("category") or ""
    if verdict["state"] == "INCLUDE" and cat not in EXPECTED_CATEGORIES:
        out["state"] = "UNCERTAIN"
        out["reason"] = "malformed"
        return out
    out["state"] = verdict["state"]
    out["category"] = cat if verdict["state"] == "INCLUDE" else ""
    if verdict.get("reason"):
        out["reason"] = str(verdict["reason"])[:300]
    else:
        out["reason"] = "judge_batch"
    if verdict.get("evidence_span"):
        out["evidence_span"] = str(verdict["evidence_span"])[:300]
    if "identity_uncertain" in verdict:
        out["food_identity_uncertain"] = bool(verdict["identity_uncertain"])
    return out


def load_protocol():
    with open(_PROTOCOL_PATH, encoding="utf-8") as fh:
        return _json.load(fh)


def merge_shards(paths, candidate_ids):
    merged = {}
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            data = _json.load(fh)
        if not isinstance(data, dict):
            raise ValueError(f"shard not an object: {path}")
        for pid, v in data.items():
            if pid in merged:
                raise ValueError(f"duplicate verdict: {pid}")
            if not isinstance(v, dict) or v.get("state") not in _STATES:
                raise ValueError(f"bad state {pid}: {v}")
            cat = v.get("category") or ""
            if v["state"] == "INCLUDE" and cat not in EXPECTED_CATEGORIES:
                raise ValueError(f"bad category {pid}: {cat}")
            if v["state"] != "INCLUDE" and cat != "":
                raise ValueError(f"non-INCLUDE with category {pid}: {cat}")
            merged[pid] = v
    want = set(candidate_ids)
    if set(merged) != want:
        raise ValueError(
            f"coverage mismatch missing={sorted(want - set(merged))[:5]} "
            f"extra={sorted(set(merged) - want)[:5]}")
    return merged


def assert_overwrite_allowed(results_path, verdicts_given, force):
    if verdicts_given or force:
        return
    if not os.path.exists(results_path):
        return
    with open(results_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = _json.loads(line)
            if rec.get("frame") == "candidate" and rec.get("reason") not in (None, "llm_pending"):
                raise RuntimeError(
                    "refusing to overwrite judged screening results without "
                    "verdicts; pass a verdicts file or --force")


def run_screening(verdicts=None, out_dir=None):
    out_dir = out_dir or _BASE
    protocol = load_protocol()
    results = []
    candidates = []
    with open(_PRODUCTS_CSV, encoding="utf-8", errors="replace", newline="") as fh:
        for row in _csv.DictReader(fh):
            rec = classify_rule(row, protocol)
            if rec["frame"] == "candidate":
                candidates.append({
                    "product_id": rec["product_id"],
                    "title": row.get("product_name") or "",
                    "specifications": row.get("specifications") or "",
                    "evidence_term": rec["evidence_span"],
                })
                if verdicts and rec["product_id"] in verdicts:
                    rec = apply_verdict(rec, verdicts[rec["product_id"]] or {})
                else:
                    rec["reason"] = "llm_pending"
            results.append(rec)
    with open(os.path.join(out_dir, "food_screening_results.jsonl"), "w", encoding="utf-8") as fh:
        for rec in results:
            fh.write(_json.dumps(rec, ensure_ascii=False) + "\n")
    with open(os.path.join(out_dir, "candidate_subset.jsonl"), "w", encoding="utf-8") as fh:
        for cand in candidates:
            fh.write(_json.dumps(cand, ensure_ascii=False) + "\n")
    from collections import Counter
    frames = Counter(r["frame"] for r in results)
    states = Counter(r["state"] for r in results)
    print("frames:", dict(frames))
    print("states:", dict(states))
    print("total:", len(results))
    return results


def main():
    args = [a for a in _sys.argv[1:] if not a.startswith("--")]
    force = "--force" in _sys.argv
    verdicts = None
    if "--merge-shards" in _sys.argv:
        cand_path = os.path.join(_BASE, "candidate_subset.jsonl")
        cand_ids = []
        with open(cand_path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    cand_ids.append(_json.loads(line)["product_id"])
        shard_dir = os.path.join(_BASE, "shards")
        paths = sorted(os.path.join(shard_dir, f)
                       for f in os.listdir(shard_dir)
                       if f.startswith("verdicts_") and f.endswith(".json"))
        verdicts = merge_shards(paths, cand_ids)
        out_path = os.path.join(_BASE, "llm_verdicts.json")
        with open(out_path, "w", encoding="utf-8") as fh:
            _json.dump(verdicts, fh, ensure_ascii=False, indent=1)
        print("merged shards:", len(verdicts), "-&gt;", out_path)
    elif args:
        with open(args[0], encoding="utf-8") as fh:
            verdicts = _json.load(fh)
    assert_overwrite_allowed(
        os.path.join(_BASE, "food_screening_results.jsonl"),
        verdicts_given=verdicts is not None, force=force)
    run_screening(verdicts=verdicts)


if __name__ == "__main__":
    main()
