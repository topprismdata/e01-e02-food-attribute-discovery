"""A1 delivery-contract acceptance checks (WP08). Exit 0 only if all groups pass."""
import csv
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from e01.reference import validate_reference

BASE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = [
    "source_manifest.json",
    "dataset_audit.json",
    "node_type_frequency.csv",
    "food_scope.md",
    "screening_protocol.json",
    "food_screening_results.jsonl",
    "screening_audit.csv",
    "reference_normative.jsonl",
    "reference_observable.jsonl",
    "pilot_cohort_manifest.json",
    "evaluation_protocol.json",
    "SHA256SUMS",
]


EXPECTED_HEAD = "d0f15e3eb8eb3c870e404b5582b8c2a58b38b550"
EXPECTED_BLOBS = {
    "lazada_autopkg_kg_nodes.csv": "3e369a76237eddb72893e506481cb906d7b928b3",
    "lazada_autopkg_kg_edges.csv": "4707bfa41d61efca3c75bdee903f85445f1cb079",
    "lazada_autopkg_product_data_url.csv": "cba7b367fcb0268adcf4ee5930c19ee932448ff7",
    "lazada_autopkg_product_data_file_path.csv": "d62993ef92c4b426c0a686b1239382b4a87bb94b",
}


def _sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _check(name, fn):
    try:
        ok, detail = fn()
    except Exception as exc:
        ok, detail = False, str(exc)[:200]
    return {"name": name, "pass": bool(ok), "detail": detail}


def _check_reference_valid(base_dir):
    with open(os.path.join(base_dir, "pilot_cohort_manifest.json"), encoding="utf-8") as fh:
        m = json.load(fh)
    ids = set(e["product_id"] for e in m["dev"] + m["eval"])
    e1 = validate_reference(os.path.join(base_dir, "reference_normative.jsonl"), "normative")
    e2 = validate_reference(os.path.join(base_dir, "reference_observable.jsonl"), "observable", ids)
    if e1 or e2:
        return False, f"normative_errors={len(e1)} observable_errors={len(e2)}"
    of_path = os.path.join(base_dir, "reference_observable_freeze.json")
    if not os.path.exists(of_path):
        return False, "reference_observable_freeze.json missing"
    with open(of_path, encoding="utf-8") as fh:
        of = json.load(fh)
    if of.get("human_review") != "COMPLETE":
        return False, f"REF-O human_review={of.get('human_review')} not COMPLETE"
    if of.get("output_sha256") != _sha256(os.path.join(base_dir, "reference_observable.jsonl")):
        return False, "REF-O freeze sha mismatch"
    nf_path = os.path.join(base_dir, "reference_normative_freeze.json")
    if not os.path.exists(nf_path):
        return False, "reference_normative_freeze.json missing"
    with open(nf_path, encoding="utf-8") as fh:
        nf = json.load(fh)
    if nf.get("expert_review") != "COMPLETE":
        return False, f"REF-N expert_review={nf.get('expert_review')} not COMPLETE"
    if nf.get("sha256") != _sha256(os.path.join(base_dir, "reference_normative.jsonl")):
        return False, "REF-N freeze sha mismatch"
    return True, "both refs valid and human-reviewed COMPLETE"


def _check_signoff(base_dir):
    path = os.path.join(base_dir, "g1_signoff.json")
    if not os.path.exists(path):
        return False, "g1_signoff.json missing"
    with open(path, encoding="utf-8") as fh:
        s = json.load(fh)
    if s.get("decision") != "APPROVED":
        return False, f"decision={s.get('decision')}"
    if not str(s.get("approver") or "").strip():
        return False, "approver empty"
    expected = {"pilot_total": 80, "dev": 24, "eval": 56,
                "audit_total": 400, "precision_min": 0.95, "wilson_min": 0.90}
    if s.get("frozen_numbers") != expected:
        return False, f"frozen_numbers mismatch: {s.get('frozen_numbers')}"
    sp = _sha256(os.path.join(base_dir, "screening_protocol.json"))
    ep = _sha256(os.path.join(base_dir, "evaluation_protocol.json"))
    if s.get("screening_protocol_sha256") != sp:
        return False, "screening protocol sha mismatch"
    if s.get("evaluation_protocol_sha256") != ep:
        return False, "evaluation protocol sha mismatch"
    with open(os.path.join(base_dir, "evaluation_protocol.json"), encoding="utf-8") as fh:
        status = json.load(fh).get("status")
    if status not in ("APPROVED", "FROZEN"):
        return False, f"evaluation_protocol status={status} not APPROVED/FROZEN"
    return True, f"approver={s.get('approver')} decision=APPROVED"


def run_checks(base_dir, required=None):
    if required is None:
        required = REQUIRED
    checks = []

    def artifacts_exist():
        missing = [n for n in required if not os.path.exists(os.path.join(base_dir, n))]
        return (not missing), ("missing: " + ", ".join(missing) if missing else f"{len(required)} present")

    def sha256sums_match():
        sums_path = os.path.join(base_dir, "SHA256SUMS")
        if not os.path.exists(sums_path):
            return False, "SHA256SUMS missing"
        listed = {}
        with open(sums_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                parts = line.split(None, 1)
                if len(parts) == 2:
                    listed[parts[1].strip()] = parts[0].strip()
        bad = []
        for name, want in listed.items():
            p = os.path.join(base_dir, name)
            if not os.path.exists(p) or _sha256(p) != want:
                bad.append(name)
        for name in required:
            if name != "SHA256SUMS" and name not in listed:
                bad.append(name + " (not listed)")
        return (not bad), ("mismatch/missing: " + ", ".join(bad) if bad else f"{len(listed)} entries match")

    def dataset_audit_numbers():
        with open(os.path.join(base_dir, "dataset_audit.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        with open(os.path.join(base_dir, "source_manifest.json"), encoding="utf-8") as fh:
            sm = json.load(fh)
        head_ok = sm.get("head") == EXPECTED_HEAD
        blobs_ok = all((sm.get("blobs") or {}).get(k) == v
                       for k, v in EXPECTED_BLOBS.items())
        n = d["nodes"]
        closed = (n["top4_rows"] + n["mid_5_40_rows"] + n["rest_rows"] == n["total"])
        freq_total = 0
        freq_rows = 0
        with open(os.path.join(base_dir, "node_type_frequency.csv"), encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh):
                freq_rows += 1
                freq_total += int(r["count"])
        ok = (n["total"] == 133920 and n["distinct_types"] == 6174 and closed
              and freq_total == 133920 and freq_rows == 6174
              and head_ok and blobs_ok)
        return ok, (f"total={n['total']} types={n['distinct_types']} "
                    f"freq_sum={freq_total} freq_rows={freq_rows} "
                    f"head_ok={head_ok} blobs_ok={blobs_ok}")

    def screening_gate():
        with open(os.path.join(base_dir, "food_screening_results.jsonl"), encoding="utf-8") as fh:
            total = sum(1 for line in fh if line.strip())
        with open(os.path.join(base_dir, "screening_audit_stats.json"), encoding="utf-8") as fh:
            stats = json.load(fh)
        ok = total == 36927 and stats.get("passed") is True and stats.get("status") == "READY"
        return ok, f"results={total} status={stats.get('status')} passed={stats.get('passed')}"

    def reference_valid():
        return _check_reference_valid(base_dir)

    def cohort_disjoint():
        with open(os.path.join(base_dir, "pilot_cohort_manifest.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        from e01.cohort import group_families
        results = {}
        with open(os.path.join(base_dir, "food_screening_results.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    if rec.get("state") == "INCLUDE":
                        results[rec["product_id"]] = rec
        products = {}
        prod_path = os.path.join(os.path.dirname(base_dir), "AutoPKG", "data",
                                 "lazada_autopkg_product_data_file_path.csv")
        with open(prod_path, encoding="utf-8", errors="replace", newline="") as fh:
            for r in csv.DictReader(fh):
                if r["product_id"] in results:
                    products[r["product_id"]] = r
        joined = []
        for pid, rec in results.items():
            prod = products.get(pid, {})
            joined.append({"product_id": pid,
                           "product_name": prod.get("product_name") or "",
                           "category": rec.get("category") or "",
                           "state": "INCLUDE"})
        fams = group_families(joined)
        dev_ids = set(e["product_id"] for e in m["dev"])
        eval_ids = set(e["product_id"] for e in m["eval"])
        crossed = 0
        for pids in fams.values():
            s = set(pids)
            if s & dev_ids and s & eval_ids:
                crossed += 1
        quotas = {"beverage_non_alcoholic": (5, 11), "dairy": (5, 11),
                  "condiment_sauce": (5, 11), "snack_candy": (5, 11),
                  "grain_staple": (4, 12)}
        counts_ok = all(m["counts"][c]["dev"] == q[0] and m["counts"][c]["eval"] == q[1]
                        for c, q in quotas.items())
        ok = crossed == 0 and counts_ok and not (dev_ids & eval_ids)
        return ok, f"crossed_families={crossed} counts_ok={counts_ok} dev={len(dev_ids)} eval={len(eval_ids)}"

    def protocols_fields():
        with open(os.path.join(base_dir, "screening_protocol.json"), encoding="utf-8") as fh:
            sp = json.load(fh)
        with open(os.path.join(base_dir, "evaluation_protocol.json"), encoding="utf-8") as fh:
            ep = json.load(fh)
        llm = sp.get("llm_b10a") or {}
        core = ["model", "prompt_version", "temperature", "batch_size", "max_retries", "abstain_rule"]
        llm_ok = all((llm.get(k) or llm.get(k) == 0) for k in core)
        status_ok = ep.get("status") in ("PROPOSED", "APPROVED", "FROZEN")
        return bool(llm_ok and status_ok), f"b10a_filled={llm_ok} eval_status={ep.get('status')}"

    def signoff():
        return _check_signoff(base_dir)

    checks.append(_check("artifacts_exist", artifacts_exist))
    checks.append(_check("sha256sums_match", sha256sums_match))
    checks.append(_check("dataset_audit_numbers", dataset_audit_numbers))
    checks.append(_check("screening_gate", screening_gate))
    checks.append(_check("reference_valid", reference_valid))
    checks.append(_check("cohort_disjoint", cohort_disjoint))
    checks.append(_check("protocols_fields", protocols_fields))
    checks.append(_check("signoff", signoff))
    return {"checks": checks, "all_pass": all(c["pass"] for c in checks)}


def main():
    out = run_checks(BASE)
    for c in out["checks"]:
        print(f"[{'PASS' if c['pass'] else 'FAIL'}] {c['name']}: {c['detail']}")
    passed = sum(1 for c in out["checks"] if c["pass"])
    print(f"passed {passed}/{len(out['checks'])} all_pass={out['all_pass']}")
    raise SystemExit(0 if out["all_pass"] else 1)


if __name__ == "__main__":
    main()
