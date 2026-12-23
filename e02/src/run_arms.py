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
            rejected = []
            raw_outputs = []
        else:
            result = run_arm(snapshot, attrs, providers[arm], ArmConfig(arm=arm))
            facts, evidence, failures = result["facts"], result["evidence"], result["failures"]
            rejected = result.get("rejected", [])
            raw_outputs = result.get("raw_outputs", [])
        records = {"facts": facts, "evidence": evidence, "raw_outputs": raw_outputs,
                   "rejected": rejected, "failures": failures}
        info = {kind: len(recs) for kind, recs in records.items()}
        info["outcomes"] = len(products)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            for kind, recs in records.items():
                path = os.path.join(out_dir, "arm_%s_%s.jsonl" % (arm.lower(), kind))
                _write_jsonl(path, recs)
                info[kind + "_sha256"] = _sha256(path)
        else:
            for kind, recs in records.items():
                info[kind + "_sha256"] = hashlib.sha256(canonical_json(recs)).hexdigest()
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


def verify_sealed(manifest, out_dir, expected_arms=("A", "B", "C"),
                  expected_manifest_sha256=None):
    if expected_manifest_sha256 is not None:
        _body = json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
        if __import__("hashlib").sha256(_body).hexdigest() != expected_manifest_sha256:
            return False
    arms = manifest.get("arms", {})
    if set(arms.keys()) != set(expected_arms):
        return False
    for arm, info in arms.items():
        for kind in ("facts", "evidence", "raw_outputs", "rejected", "failures"):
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
