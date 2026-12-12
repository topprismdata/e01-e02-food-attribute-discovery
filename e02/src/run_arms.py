"""E02-F T09 executor: run arms A/B/C, seal candidate outputs with hashes."""
import hashlib
import json
import os

try:
    from arm_a import extract_facts
    from arms_bc import ArmConfig, DemoLocalProvider, run_arm
    from ingest import canonical_json
except ImportError:
    from e02.src.arm_a import extract_facts
    from e02.src.arms_bc import ArmConfig, DemoLocalProvider, run_arm
    from e02.src.ingest import canonical_json


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _write_jsonl(path, records):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")


def run_executor(snapshot, attrs, providers=None, out_dir=None, brand_lexicon=None):
    if providers is None:
        providers = {"B": DemoLocalProvider(), "C": DemoLocalProvider()}
    products = snapshot.get("products", [])
    arms = {}
    for arm in ("A", "B", "C"):
        if arm == "A":
            facts, evidence, _log = extract_facts(snapshot, attrs, brand_lexicon=brand_lexicon)
            failures = []
        else:
            result = run_arm(snapshot, attrs, providers[arm], ArmConfig(arm=arm))
            facts, evidence, failures = result["facts"], result["evidence"], result["failures"]
        info = {
            "facts": len(facts),
            "evidence": len(evidence),
            "failures": len(failures),
            "outcomes": len(products),
        }
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            facts_path = os.path.join(out_dir, "arm_%s_facts.jsonl" % arm.lower())
            evidence_path = os.path.join(out_dir, "arm_%s_evidence.jsonl" % arm.lower())
            _write_jsonl(facts_path, facts)
            _write_jsonl(evidence_path, evidence)
            info["facts_sha256"] = _sha256(facts_path)
            info["evidence_sha256"] = _sha256(evidence_path)
        else:
            info["facts_sha256"] = hashlib.sha256(canonical_json(facts)).hexdigest()
            info["evidence_sha256"] = hashlib.sha256(canonical_json(evidence)).hexdigest()
        arms[arm] = info
    manifest = {
        "status": "SEALED_DEMO",
        "snapshot_id": snapshot.get("snapshot_id"),
        "arms": arms,
    }
    if out_dir:
        with open(os.path.join(out_dir, "run_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(manifest, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    return manifest


def verify_sealed(manifest, out_dir, expected_arms=("A", "B", "C")):
    arms = manifest.get("arms", {})
    if set(arms.keys()) != set(expected_arms):
        return False
    for arm, info in arms.items():
        for kind in ("facts", "evidence"):
            path = os.path.join(out_dir, "arm_%s_%s.jsonl" % (arm.lower(), kind))
            if not os.path.exists(path):
                return False
            if _sha256(path) != info.get(kind + "_sha256"):
                return False
            with open(path, encoding="utf-8") as fh:
                count = sum(1 for line in fh if line.strip())
            if count != info.get(kind):
                return False
    return True
