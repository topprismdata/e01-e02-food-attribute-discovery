"""Dataset audit outputs for WP01: manifest, frequency table, audit JSON."""
import csv
import json
import os
import re
import sys
from collections import Counter

csv.field_size_limit(sys.maxsize)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from e01.manifest import DATA_FILES, audit_nodes, build_manifest

REPO = r"D:\projects\AutoPKG"
BASE = os.path.dirname(os.path.abspath(__file__))
PID_RE = re.compile(r"^\d+\.([A-Z]{2})$")
EMPTY = {"", "null", "[]"}


def _is_empty(v):
    return v is None or v.strip().lower() in EMPTY


def _read_csv(name):
    path = os.path.join(REPO, "data", name)
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        yield from csv.DictReader(fh)


def main():
    manifest = build_manifest(REPO)
    with open(os.path.join(BASE, "source_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)

    nodes = list(_read_csv("lazada_autopkg_kg_nodes.csv"))
    audit = audit_nodes(nodes)
    by_id = {r["node_id"]: (r["node_type"], r["node_name"]) for r in nodes}

    counts = Counter(r["node_type"] for r in nodes)
    with open(os.path.join(BASE, "node_type_frequency.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["node_type", "count", "share_pct"])
        for node_type, count in sorted(counts.items(), key=lambda kv: kv[1], reverse=True):
            w.writerow([node_type, count, f"{100.0 * count / len(nodes):.4f}"])

    incoming = []
    outgoing = []
    edge_rows = 0
    edge_types = Counter()
    seen_edges = set()
    orphans = 0
    node_ids = set(by_id)
    endpoints = set()
    for r in _read_csv("lazada_autopkg_kg_edges.csv"):
        edge_rows += 1
        s = (r["source_node_id"] or "").strip()
        t = (r["target_node_id"] or "").strip()
        et = (r["edge_type"] or "").strip()
        edge_types[et] += 1
        seen_edges.add((s, t, et))
        endpoints.add(s)
        endpoints.add(t)
        if (s and s not in node_ids) or (t and t not in node_ids):
            orphans += 1
        if t == "110805":
            st, sn = by_id.get(s, ("?", "?"))
            incoming.append({"source": s, "source_type": st, "source_name": sn, "edge_type": et})
        if s == "110805":
            tt, tn = by_id.get(t, ("?", "?"))
            outgoing.append({"target": t, "target_type": tt, "target_name": tn, "edge_type": et})

    markets = Counter()
    nonempty = Counter()
    url_rows = 0
    for r in _read_csv("lazada_autopkg_product_data_url.csv"):
        url_rows += 1
        pid = (r.get("product_id") or "").strip()
        m = PID_RE.match(pid)
        if m:
            markets[m.group(1)] += 1
        for col in r:
            if not _is_empty(r[col]):
                nonempty[col] += 1

    n1105 = by_id.get("110805", ("?", "?"))
    desc = ""
    for r in nodes:
        if r["node_id"] == "110805":
            desc = r.get("description") or ""
            break

    audit_json = {
        "head": manifest["head"],
        "files": manifest["files"],
        "images_classification": manifest["images_classification"],
        "authorization": manifest["authorization"],
        "nodes": audit,
        "node_110805": {
            "node_type": n1105[0],
            "node_name": n1105[1],
            "description": desc[:300],
            "classification": "SEMANTIC_DESCRIPTION_ANOMALY_CONFIRMED",
            "note": "brand value usage is coherent; anomaly is the shared digital-audio description template on key 16712 propagated to value 110805; systemic pollution not established",
            "incoming": incoming,
            "outgoing": outgoing,
        },
        "edges": {
            "rows": edge_rows,
            "distinct_edges": len(seen_edges),
            "orphan_rows": orphans,
            "type_counts": dict(edge_types),
            "isolated_nodes": len(node_ids - endpoints),
        },
        "products_url": {
            "rows": url_rows,
            "markets": dict(markets),
            "nonempty": dict(nonempty),
        },
    }
    with open(os.path.join(BASE, "dataset_audit.json"), "w", encoding="utf-8") as fh:
        json.dump(audit_json, fh, ensure_ascii=False, indent=1)
    print("nodes:", audit)
    print("edges rows/distinct/orphans/isolated:",
          edge_rows, len(seen_edges), orphans, audit_json["edges"]["isolated_nodes"])
    print("110805 incoming:", incoming)


if __name__ == "__main__":
    main()
