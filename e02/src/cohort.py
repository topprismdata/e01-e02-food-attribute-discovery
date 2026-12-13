"""E02-F T13 cohort builder: family-grouped deterministic DEV/EVAL/STRESS split."""
import argparse
import hashlib
import json
import os
import re

CAPACITY_RE = re.compile(r"^\d+(ml|g|kg|oz|pack|pcs|l)$")
POLICY_VERSION = "e02-cohort-v2"


def _market(product_id):
    return product_id.rsplit(".", 1)[-1] if "." in product_id else ""


def _tokens(row):
    text = (row.get("product_name") or "").lower()
    out = []
    for tok in re.findall(r"\w+", text):
        if len(tok) == 1:
            continue
        if CAPACITY_RE.match(tok):
            continue
        out.append(tok)
    return out


def family_key(row):
    toks = sorted(set(_tokens(row)))[:6]
    if not toks:
        return "singleton:" + (row.get("product_id") or "")
    return "-".join(toks) + "@" + _market(row.get("product_id") or "")


def build_cohort(rows, seed=20261212, exclude_ids=None, history_rows=None):
    excluded = set(exclude_ids or [])
    excluded_contaminated = []
    token_sets = {row["product_id"]: set(_tokens(row)) for row in rows}
    for hrow in history_rows or []:
        excluded.add(hrow["product_id"])
        token_sets.setdefault(hrow["product_id"], set()).update(_tokens(hrow))
    parent = {pid: pid for pid in token_sets}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    pids = sorted(token_sets)
    for i in range(len(pids)):
        for j in range(i + 1, len(pids)):
            sa, sb = token_sets[pids[i]], token_sets[pids[j]]
            if not sa or not sb:
                continue
            union_n = len(sa | sb)
            if union_n and len(sa & sb) / union_n >= 0.7:
                union(pids[i], pids[j])
    comps = {}
    for pid in pids:
        comps.setdefault(find(pid), []).append(pid)
    families = {}
    dev, ev, stress = [], [], []
    for rep in sorted(comps):
        members = sorted(comps[rep])
        if any(pid in excluded for pid in members):
            excluded_contaminated.extend(pid for pid in members if pid not in excluded)
            continue
        families[rep] = members
        digest = hashlib.sha256(("%s|%s" % (rep, seed)).encode("utf-8")).hexdigest()
        pct = int(digest[:8], 16) / 0xFFFFFFFF
        if 0.30 > pct:
            dev.extend(members)
        elif 0.90 > pct:
            ev.extend(members)
        else:
            stress.extend(members)
    return {
        "policy_version": POLICY_VERSION,
        "seed": seed,
        "dev": sorted(dev),
        "eval": sorted(ev),
        "stress": sorted(stress),
        "families": families,
        "excluded_contaminated": sorted(excluded_contaminated),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="E02-F cohort manifest builder")
    _root = __import__("pathlib").Path(__file__).resolve().parents[2]
    ap.add_argument("--snapshot-dir", default=str(_root / "e02" / "reports" / "snapshot_cohort80"))
    ap.add_argument("--out", default=str(_root / "e02" / "reports" / "cohort_manifest_e02.json"))
    ap.add_argument("--exclude-cohort", help="E01-style manifest JSON whose dev/eval ids are excluded wholesale")
    ap.add_argument("--history-snapshot-dir", help="snapshot dir whose titles contaminate joined components")
    args = ap.parse_args(argv)
    titles = {}
    with open(os.path.join(args.snapshot_dir, "source_records.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                if rec.get("source_field") == "title":
                    titles[rec["product_id"]] = rec["raw_text"]
    rows = [{"product_id": pid, "product_name": titles.get(pid, "")} for pid in sorted(titles)]
    exclude_ids = None
    if args.exclude_cohort:
        with open(args.exclude_cohort, encoding="utf-8") as fh:
            prior = json.load(fh)
        raw_ids = list(prior.get("dev", [])) + list(prior.get("eval", []))
        exclude_ids = {(x["product_id"] if isinstance(x, dict) else x) for x in raw_ids}
    history_rows = None
    if args.history_snapshot_dir:
        htitles = {}
        with open(os.path.join(args.history_snapshot_dir, "source_records.jsonl"), encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rec = json.loads(line)
                    if rec.get("source_field") == "title":
                        htitles[rec["product_id"]] = rec["raw_text"]
        history_rows = [{"product_id": pid, "product_name": htitles.get(pid, "")}
                        for pid in sorted(htitles)]
    manifest = build_cohort(rows, exclude_ids=exclude_ids, history_rows=history_rows)
    dev, ev, stress = set(manifest["dev"]), set(manifest["eval"]), set(manifest["stress"])
    assert not (dev & ev) and not (dev & stress) and not (ev & stress)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(manifest, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    print("cohort dev=%d eval=%d stress=%d families=%d" % (len(dev), len(ev), len(stress), len(manifest["families"])))
    print("written:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
