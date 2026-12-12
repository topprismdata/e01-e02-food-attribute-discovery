"""E02-F T13 cohort builder: family-grouped deterministic DEV/EVAL/STRESS split."""
import argparse
import hashlib
import json
import os
import re

CAPACITY_RE = re.compile(r"^\d+(ml|g|kg|oz|pack|pcs|l)$")
POLICY_VERSION = "e02-cohort-v1"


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


def build_cohort(rows, seed=20261212):
    families = {}
    for row in rows:
        families.setdefault(family_key(row), []).append(row["product_id"])
    for key in families:
        families[key] = sorted(families[key])
    dev, ev, stress = [], [], []
    for fam in sorted(families):
        digest = hashlib.sha256(("%s|%s" % (fam, seed)).encode("utf-8")).hexdigest()
        pct = int(digest[:8], 16) / 0xFFFFFFFF
        if 0.30 > pct:
            dev.extend(families[fam])
        elif 0.90 > pct:
            ev.extend(families[fam])
        else:
            stress.extend(families[fam])
    return {
        "policy_version": POLICY_VERSION,
        "seed": seed,
        "dev": sorted(dev),
        "eval": sorted(ev),
        "stress": sorted(stress),
        "families": families,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="E02-F cohort manifest builder")
    ap.add_argument("--snapshot-dir", default=r"D:/projects/e02/reports/snapshot_cohort80")
    ap.add_argument("--out", default=r"D:/projects/e02/reports/cohort_manifest_e02.json")
    args = ap.parse_args(argv)
    titles = {}
    with open(os.path.join(args.snapshot_dir, "source_records.jsonl"), encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                rec = json.loads(line)
                if rec.get("source_field") == "title":
                    titles[rec["product_id"]] = rec["raw_text"]
    rows = [{"product_id": pid, "product_name": titles.get(pid, "")} for pid in sorted(titles)]
    manifest = build_cohort(rows)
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
