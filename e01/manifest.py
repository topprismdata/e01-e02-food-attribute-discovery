"""Source manifest lock and SHA256SUMS checkpoints (WP01)."""
import csv
import hashlib
import os
import subprocess
import sys
from collections import Counter

csv.field_size_limit(sys.maxsize)

DATA_FILES = [
    "lazada_autopkg_kg_nodes.csv",
    "lazada_autopkg_kg_edges.csv",
    "lazada_autopkg_product_data_url.csv",
    "lazada_autopkg_product_data_file_path.csv",
]
PRODUCT_FILES = [
    "lazada_autopkg_product_data_url.csv",
    "lazada_autopkg_product_data_file_path.csv",
]
DEFAULT_ARTIFACTS = [
    "source_manifest.json",
    "dataset_audit.json",
    "node_type_frequency.csv",
    "food_scope.md",
    "screening_protocol.json",
    "food_screening_results.jsonl",
    "screening_audit.csv",
    "reference_normative.jsonl",
    "reference_observable.jsonl",
    "reference_observable_dev.jsonl",
    "reference_observable_eval.jsonl",
    "reference_observable_evidence.jsonl",
    "reference_observable_evidence_final.jsonl",
    "reference_observable_review_decisions.jsonl",
    "reference_observable_supplement_decisions.jsonl",
    "reference_observable_dedupe_audit.jsonl",
    "reference_observable_eval_units_diff.csv",
    "reference_observable_human_review.csv",
    "screening_adjudication_recommendation.csv",
    "reference_normative_expert_review.csv",
    "reference_observable_high_risk_review.csv",
    "reference_observable_eval_units.csv",
    "reference_normative_v1_v2_diff.csv",
    "reference_normative_sources.csv",
    "pilot_cohort_manifest.json",
    "evaluation_protocol.json",
    "screening_audit_stats.json",
    "reference_observable_freeze.json",
    "reference_normative_freeze.json",
    "audit_labels_supplement.csv",
    "g1_signoff.json",
]
EMPTY = {"", "null", "[]"}


def _is_empty(v):
    return v is None or v.strip().lower() in EMPTY


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _count_rows(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        return sum(1 for _ in csv.DictReader(fh))


def _images_classification(path):
    out = {"url": 0, "local": 0, "empty": 0}
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh):
            img = (row.get("images") or "").strip()
            if _is_empty(img):
                out["empty"] += 1
            elif "http" in img.lower():
                out["url"] += 1
            else:
                out["local"] += 1
    return out


def _git_out(repo_dir, args):
    try:
        r = subprocess.run(["git"] + args, cwd=repo_dir, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def audit_nodes(rows):
    counts = Counter(r["node_type"] for r in rows)
    items = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    total = sum(counts.values())
    assert total == len(rows)
    return {
        "total": total,
        "distinct_types": len(counts),
        "top4_rows": sum(v for k, v in items[:4]),
        "mid_5_40_rows": sum(v for k, v in items[4:40]),
        "rest_rows": sum(v for k, v in items[40:]),
    }


def build_manifest(repo_dir, require_git=True):
    data_dir = os.path.join(repo_dir, "data")
    files = {}
    for name in DATA_FILES:
        path = os.path.join(data_dir, name)
        if os.path.exists(path):
            files[name] = {
                "path": "data/" + name,
                "sha256": _sha256(path),
                "bytes": os.path.getsize(path),
                "rows": _count_rows(path),
            }
    blobs = {}
    for line in _git_out(repo_dir, ["ls-tree", "HEAD", "--", "data/"]).splitlines():
        if "\t" in line:
            meta, path = line.split("\t", 1)
            parts = meta.split()
            if len(parts) >= 3:
                blobs[path.split("/")[-1]] = parts[2]
    images = {}
    for name in PRODUCT_FILES:
        path = os.path.join(data_dir, name)
        if os.path.exists(path):
            images[name] = _images_classification(path)
    head = _git_out(repo_dir, ["rev-parse", "HEAD"]) or None
    if require_git and (not head or not blobs):
        raise RuntimeError(
            f"git HEAD/blobs unavailable for {repo_dir}; "
            "refusing incomplete manifest (require_git=False only for fixtures)")
    return {
        "repo": os.path.abspath(repo_dir),
        "head": head,
        "blobs": blobs,
        "files": files,
        "images_classification": images,
        "authorization": {
            "intended_use": "INTERNAL_RESEARCH",
            "rights_status": "UNVERIFIED",
            "external_distribution": "BLOCKED",
            "commercial_use": "BLOCKED",
        },
    }


def write_sha256sums(base_dir=".", names=None):
    if names is None:
        names = DEFAULT_ARTIFACTS
    lines = []
    for name in names:
        path = os.path.join(base_dir, name)
        if os.path.exists(path):
            lines.append(f"{_sha256(path)}  {name}")
    out = os.path.join(base_dir, "SHA256SUMS")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + ("\n" if lines else ""))
    return out
