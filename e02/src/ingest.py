"""E02-F T05 deterministic ingest: snapshot builder and subject graph."""
import argparse
import copy
import csv
import hashlib
import json
import os

SCHEMA_VERSION = "e02-draft-0.1"
CANONICALIZATION_VERSION = "v1"
INGEST_POLICY_VERSION = "v1"
FIELDS = ["title", "description", "specifications"]
FIELD_SOURCES = {"title": "product_name", "description": "description",
                 "specifications": "specifications"}


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _field_state(raw):
    if raw is None:
        return "", "MISSING_SOURCE"
    if raw == "null":
        return "null", None
    if raw == "":
        return "", "EMPTY_SOURCE"
    return raw, None


def load_product_rows(csv_path, product_ids=None):
    with open(csv_path, encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        inventory = list(reader.fieldnames or [])
        rows = []
        wanted = set(product_ids) if product_ids is not None else None
        for row in reader:
            if wanted is not None and row.get("product_id") not in wanted:
                continue
            rows.append(dict(row))
    return rows, inventory


def build_snapshot(rows, subjects_extra=None, evidence_records=None,
                   candidate_subjects=None, file_hashes=None):
    ordered = sorted(rows, key=lambda r: str(r.get("product_id") or ""))
    field_inventory = sorted({k for r in ordered for k in r.keys()})
    source_records = []
    products = []
    subjects = []
    evidence = [copy.deepcopy(e) for e in sorted(evidence_records or [],
                        key=lambda e: str(e.get("evidence_id") or ""))]
    for row in ordered:
        pid = str(row.get("product_id") or "")
        source_ids = []
        for field in FIELDS:
            raw = row.get(FIELD_SOURCES[field])
            raw_text, missing_reason = _field_state(raw)
            source_id = "%s:%s" % (pid, field)
            source_ids.append(source_id)
            source_records.append({
                "source_id": source_id,
                "product_id": pid,
                "source_field": field,
                "raw_text": raw_text,
                "missing_reason": missing_reason,
                "sha256": _sha256_bytes(raw_text.encode("utf-8")),
            })
        products.append({"product_id": pid, "family_id": None,
                         "product_type": None, "source_ids": source_ids})
        subjects.append({
            "subject_id": "%s:PRODUCT" % pid,
            "product_id": pid,
            "subject_kind": "PRODUCT",
            "parent_id": None,
            "quantity": None,
            "count_unit": None,
            "identity_evidence_ids": [],
        })
    for extra in subjects_extra or []:
        subjects.append(copy.deepcopy(extra))
    subjects.sort(key=lambda s: str(s.get("subject_id") or ""))
    record_sets = {
        "products": products,
        "source_records": source_records,
        "subjects": subjects,
        "evidence": evidence,
    }
    payload = {
        "schema_version": SCHEMA_VERSION,
        "canonicalization_version": CANONICALIZATION_VERSION,
        "ingest_policy_version": INGEST_POLICY_VERSION,
        "products_sha256": _sha256_bytes(canonical_json(record_sets["products"])),
        "source_records_sha256": _sha256_bytes(canonical_json(record_sets["source_records"])),
        "subjects_sha256": _sha256_bytes(canonical_json(record_sets["subjects"])),
        "evidence_sha256": _sha256_bytes(canonical_json(record_sets["evidence"])),
    }
    snapshot_id = _sha256_bytes(canonical_json(payload))
    output_hashes = {name: _sha256_bytes(canonical_json(records))
                     for name, records in record_sets.items()}
    manifest = {
        "snapshot_id": snapshot_id,
        "ingest_policy_version": INGEST_POLICY_VERSION,
        "file_hashes": file_hashes or {},
        "outputs_sha256": output_hashes,
    }
    return {
        "snapshot_id": snapshot_id,
        "manifest_sha256": _sha256_bytes(canonical_json(manifest)),
        "products": products,
        "source_records": source_records,
        "subjects": subjects,
        "evidence": evidence,
        "field_inventory": field_inventory,
        "candidate_subjects_isolated": [copy.deepcopy(s) for s in (candidate_subjects or [])],
        "outputs_sha256": output_hashes,
    }


def build_subject_graph(subjects):
    seen = {}
    for s in subjects:
        sid = s["subject_id"]
        if sid in seen:
            raise ValueError("duplicate subject_id: %s" % sid)
        seen[sid] = s
    return seen


def validate_graph(subjects, evidence_by_product=None):
    errors = []
    ids = [s["subject_id"] for s in subjects]
    if len(ids) != len(set(ids)):
        errors.append("E_DUPLICATE")
    index = {}
    for s in subjects:
        index.setdefault(s["subject_id"], s)
    roots = {}
    for s in subjects:
        if s.get("subject_kind") == "PRODUCT":
            roots.setdefault(s["product_id"], []).append(s)
    all_pids = []
    for s in subjects:
        if s["product_id"] not in all_pids:
            all_pids.append(s["product_id"])
    for pid in all_pids:
        rs = roots.get(pid, [])
        if len(rs) != 1:
            errors.append("E_ROOT")
        elif rs[0].get("parent_id") is not None:
            errors.append("E_ROOT")
    for s in subjects:
        parent_id = s.get("parent_id")
        if parent_id is None:
            if s.get("subject_kind") != "PRODUCT":
                errors.append("E_ORPHAN")
            continue
        parent = index.get(parent_id)
        if parent is None:
            errors.append("E_ORPHAN")
        elif parent["product_id"] != s["product_id"]:
            errors.append("E_CROSS_PRODUCT")
        elif s.get("subject_kind") != "VARIANT" and parent.get("subject_kind") == "VARIANT":
            errors.append("E_ORPHAN")
    for sid in index:
        seen = set()
        cur = sid
        cyclic = False
        while cur is not None and cur in index:
            if cur in seen:
                cyclic = True
                break
            seen.add(cur)
            cur = index[cur].get("parent_id")
        if cyclic:
            errors.append("E_CYCLE")
            break
    for s in subjects:
        seen = set()
        cur = s["subject_id"]
        terminal = None
        while cur is not None and cur in index and cur not in seen:
            seen.add(cur)
            terminal = index[cur]
            cur = index[cur].get("parent_id")
        if terminal is None or terminal.get("subject_kind") != "PRODUCT" or terminal.get("product_id") != s["product_id"]:
            if s.get("subject_kind") == "VARIANT" and s.get("parent_id") is None:
                continue
            errors.append("E_ORPHAN")
    for s in subjects:
        q = s.get("quantity")
        if q is not None and (isinstance(q, bool) or not isinstance(q, int) or not (q > 0)):
            errors.append("E_QUANTITY")
    if evidence_by_product is not None:
        for s in subjects:
            allowed = evidence_by_product.get(s["product_id"], set())
            for ev in s.get("identity_evidence_ids") or []:
                if ev not in allowed:
                    errors.append("E_ORPHAN")
    return list(dict.fromkeys(errors))


def total_units(subjects, root_id, target_unit):
    index = build_subject_graph(subjects)
    if root_id not in index:
        return None, "ROOT_MISSING"
    children = {}
    for s in subjects:
        if s.get("subject_kind") == "VARIANT":
            continue
        if s.get("parent_id"):
            children.setdefault(s["parent_id"], []).append(s)
    unknown = []
    cyclic = []

    def rec(node, path_product, is_root=False, seen=frozenset()):
        if node["subject_id"] in seen:
            cyclic.append(node["subject_id"])
            return 0, False
        seen = seen | {node["subject_id"]}
        kids = children.get(node["subject_id"], [])
        if not kids:
            if not is_root and node.get("count_unit") == target_unit:
                return path_product, True
            return 0, False
        total = 0
        found = False
        for child in kids:
            q = child.get("quantity")
            if q is None or isinstance(q, bool) or not isinstance(q, int) or not (q > 0):
                unknown.append(child["subject_id"])
                continue
            sub_total, sub_found = rec(child, path_product * q, False, seen)
            total += sub_total
            found = found or sub_found
        return total, found

    total, found = rec(index[root_id], 1, is_root=True)
    if cyclic:
        return None, "E_CYCLE"
    if unknown:
        return None, "QUANTITY_UNKNOWN"
    if found:
        return total, None
    root = index[root_id]
    rq = root.get("quantity")
    if (isinstance(rq, int) and not isinstance(rq, bool) and rq > 0
            and root.get("count_unit") == target_unit
            and root.get("identity_evidence_ids")):
        return rq, None
    return None, "NO_TARGET_LEAVES"


def verify_source_fields(csv_path, snapshot):
    mismatches = []
    with open(csv_path, encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        by_pid = {}
        for row in reader:
            by_pid[row.get("product_id")] = row
    for rec in snapshot.get("source_records", []):
        row = by_pid.get(rec["product_id"])
        if row is None:
            mismatches.append({"product_id": rec["product_id"],
                               "source_id": rec["source_id"], "reason": "PRODUCT_MISSING"})
            continue
        expected_text, _missing = _field_state(row.get(FIELD_SOURCES[rec["source_field"]]))
        if expected_text != rec["raw_text"]:
            mismatches.append({"product_id": rec["product_id"],
                               "source_id": rec["source_id"], "reason": "TEXT_MISMATCH"})
        elif len(expected_text) != len(rec["raw_text"]):
            mismatches.append({"product_id": rec["product_id"],
                               "source_id": rec["source_id"], "reason": "LENGTH_MISMATCH"})
        elif _sha256_bytes(expected_text.encode("utf-8")) != rec["sha256"]:
            mismatches.append({"product_id": rec["product_id"],
                               "source_id": rec["source_id"], "reason": "HASH_MISMATCH"})
    return mismatches


IMPORT_RECORDED_TIME = "2026-12-12T00:00:00Z"


def build_evidence_records(rows, product_ids, source_records=None):
    sha_map = {}
    for sr in source_records or []:
        sha_map[(sr["product_id"], sr["source_field"])] = sr["sha256"]
    kept = [r for r in rows if r.get("product_id") in product_ids]
    kept.sort(key=lambda r: (str(r.get("product_id") or ""),
                             str(r.get("source_field") or ""),
                             r.get("span_start") or 0,
                             r.get("span_end") or 0,
                             str(r.get("source_span") or ""),
                             str(r.get("split") or ""),
                             str(r.get("attribute_id") or "")))
    out = []
    for i, r in enumerate(kept, 1):
        pid = r["product_id"]
        field = r.get("source_field") or ""
        out.append({
            "evidence_id": "EV%04d" % i,
            "product_id": pid,
            "attribute_id": r.get("attribute_id"),
            "source_id": "%s:%s" % (pid, field),
            "source_field": field,
            "source_sha256": sha_map.get((pid, field), ""),
            "start": r.get("span_start"),
            "end": r.get("span_end"),
            "quote": r.get("source_span"),
            "context_refs": [],
            "discovery_method": "e01_reference_observable_v2",
            "source_group": str(r.get("split") or "cohort").lower(),
            "schema_version": SCHEMA_VERSION,
            "created_version": SCHEMA_VERSION,
            "recorded_time": IMPORT_RECORDED_TIME,
            "source_ref": "e01_reference_observable_evidence_final.jsonl",
        })
    return out


def _write_jsonl(path, records):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="E02-F deterministic snapshot ingest")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--cohort", required=True)
    ap.add_argument("--evidence")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args(argv)
    with open(args.cohort, encoding="utf-8") as fh:
        cohort = json.load(fh)
    ids = [e["product_id"] for side in ("dev", "eval") for e in cohort.get(side, [])]
    rows, inventory = load_product_rows(args.csv, ids)
    snap0 = build_snapshot(rows)
    ev_rows = []
    file_hashes = {os.path.basename(args.csv): _sha256_bytes(open(args.csv, "rb").read())}
    if args.evidence:
        with open(args.evidence, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    ev_rows.append(json.loads(line))
        file_hashes[os.path.basename(args.evidence)] = _sha256_bytes(open(args.evidence, "rb").read())
    evidence_records = build_evidence_records(ev_rows, set(ids), snap0["source_records"])
    snap = build_snapshot(rows, evidence_records=evidence_records, file_hashes=file_hashes)
    mismatches = verify_source_fields(args.csv, snap)
    ev_by_product = {}
    for rec in evidence_records:
        ev_by_product.setdefault(rec["product_id"], set()).add(rec["evidence_id"])
    graph_errors = validate_graph(snap["subjects"], ev_by_product)
    os.makedirs(args.out_dir, exist_ok=True)
    _write_jsonl(os.path.join(args.out_dir, "products.jsonl"), snap["products"])
    _write_jsonl(os.path.join(args.out_dir, "source_records.jsonl"), snap["source_records"])
    _write_jsonl(os.path.join(args.out_dir, "subjects.jsonl"), snap["subjects"])
    _write_jsonl(os.path.join(args.out_dir, "evidence.jsonl"), snap["evidence"])
    manifest = {
        "snapshot_id": snap["snapshot_id"],
        "manifest_sha256": snap["manifest_sha256"],
        "field_inventory": inventory,
        "field_policy": {
            "included_source_columns": ["product_name", "description", "specifications"],
            "excluded_source_columns": [c for c in inventory if c not in FIELD_SOURCES.values() and c != "product_id"],
            "note": "excluded columns retained in inventory only; not imported as source_records (media/highlight fields outside T04 source_field enum)",
        },
        "counts": {"products": len(snap["products"]),
                   "source_records": len(snap["source_records"]),
                   "subjects": len(snap["subjects"]),
                   "evidence": len(snap["evidence"])},
        "file_hashes": file_hashes,
        "verify_mismatches": mismatches,
        "graph_errors": graph_errors,
    }
    with open(os.path.join(args.out_dir, "snapshot_manifest.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(manifest, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    print("snapshot_id:", snap["snapshot_id"])
    print("counts:", manifest["counts"])
    print("field_inventory:", inventory)
    print("verify_mismatches:", len(mismatches), "graph_errors:", graph_errors)
    return 0 if not mismatches and not graph_errors else 2


if __name__ == "__main__":
    raise SystemExit(main())
