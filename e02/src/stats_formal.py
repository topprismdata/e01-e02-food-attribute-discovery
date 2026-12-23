"""Formal E02 statistics: stratified family-cluster paired bootstrap.

Protocol requirements (01_protocol.md §5):
- resampling unit is the product family (cluster), stratified by sampling stratum;
- paired across arms on the same resampled families;
- zero denominator is NA (never reported as a deterministic zero);
- one-sided conservative bounds support Bonferroni alpha=0.025 superiority tests
  and non-inferiority gates;
- C risk = 0 -> relative risk reduction is NA, never "100% improvement".
"""
import json
import random


def load_cohort_clusters(manifest_path):
    """Load (families, strata) from a cohort manifest.

    families: product_id -> family representative id
    strata:   family representative id -> stratum (dev/eval/stress)

    Reads e02/reports/cohort_manifest_*.json, NOT snapshot products.jsonl
    (whose family_id fields are null and would silently degrade to
    product-level resampling). Fails loudly when:
    - a family spans more than one stratum (cohort contract: family-never-split);
    - a product is assigned to more than one family;
    - a stratified product has no family assignment.
    """
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    stratum_by_product = {}
    for stratum in ("dev", "eval", "stress"):
        for pid in manifest.get(stratum, []) or []:
            if pid in stratum_by_product:
                raise ValueError("PRODUCT_IN_MULTIPLE_STRATA: %s" % pid)
            stratum_by_product[pid] = stratum
    families_raw = manifest.get("families") or {}
    families = {}
    fam_stratum = {}
    for rep, members in families_raw.items():
        if isinstance(members, dict):
            members = members.get("members", [])
        members = list(members)
        for pid in members:
            if pid in families:
                raise ValueError("PRODUCT_IN_MULTIPLE_FAMILIES: %s" % pid)
            families[pid] = rep
        seen = sorted({stratum_by_product[pid] for pid in members
                       if pid in stratum_by_product})
        if len(seen) > 1:
            raise ValueError("FAMILY_SPLIT_ACROSS_STRATA: %s -> %s" % (rep, seen))
        if seen:
            fam_stratum[rep] = seen[0]
    missing = sorted(set(stratum_by_product) - set(families))
    if missing:
        raise ValueError("COHORT_PRODUCT_WITHOUT_FAMILY: %s" % missing[0])
    families_out = {pid: fam for pid, fam in families.items()
                    if pid in stratum_by_product}
    return families_out, fam_stratum


def _quantile(ordered, p):
    n = len(ordered)
    return ordered[max(0, min(n - 1, int(p * n)))]


def _interval(diffs, alpha):
    if not diffs:
        return {"diff_ci": [None, None],
                "one_sided_lower": None,
                "one_sided_upper": None}
    ordered = sorted(diffs)
    return {
        "diff_ci": [_quantile(ordered, alpha / 2), _quantile(ordered, 1 - alpha / 2)],
        "one_sided_lower": _quantile(ordered, alpha),
        "one_sided_upper": _quantile(ordered, 1 - alpha),
    }


def _resample_families(rng, strata_families):
    for stratum in sorted(strata_families):
        fams = strata_families[stratum]
        n = len(fams)
        for _ in range(n):
            yield rng.choice(fams)


def _strata_map(family_ids, strata):
    strata_families = {}
    for fam in sorted(family_ids):
        s = strata.get(fam, "__ALL__") if strata else "__ALL__"
        strata_families.setdefault(s, []).append(fam)
    return {s: sorted(fams) for s, fams in strata_families.items()}


def _f1(tp, pred_n, gold_n):
    """F1 with protocol zero-denominator NA (returns None)."""
    if pred_n == 0 or gold_n == 0:
        return None
    prec = tp / pred_n
    rec = tp / gold_n
    return 2 * prec * rec / (prec + rec) if (prec + rec) else None


def stratified_f1_diff_ci(pred_a, pred_b, gold, families=None, strata=None,
                          iterations=1000, seed=20261212, alpha=0.05):
    per_prod = {}
    for arm, pairs in (("a", pred_a), ("b", pred_b), ("g", gold)):
        for pid, aid in pairs:
            slot = per_prod.setdefault(pid, {"a": set(), "b": set(), "g": set()})
            slot[arm].add(aid)
    products = sorted(per_prod)
    if not products:
        return {"method": "stratified_family_cluster_percentile",
                "iterations": iterations, "valid_iterations": 0,
                "na_iterations": iterations, "seed": seed, "alpha": alpha,
                "n_families": 0, "n_products": 0, "strata": {},
                "point_diff": None, "diff_ci": [None, None],
                "one_sided_lower": None, "one_sided_upper": None}
    family_of = {pid: (families.get(pid, pid) if families else pid) for pid in products}
    counts = {}
    for pid in products:
        fam = family_of[pid]
        slot = per_prod[pid]
        c = counts.setdefault(fam, {"ta": 0, "pa": 0, "tb": 0, "pb": 0, "gn": 0})
        c["ta"] += len(slot["a"] & slot["g"])
        c["pa"] += len(slot["a"])
        c["tb"] += len(slot["b"] & slot["g"])
        c["pb"] += len(slot["b"])
        c["gn"] += len(slot["g"])
    total = {"ta": 0, "pa": 0, "tb": 0, "pb": 0, "gn": 0}
    for c in counts.values():
        for k in total:
            total[k] += c[k]
    fa, fb = _f1(total["ta"], total["pa"], total["gn"]), _f1(total["tb"], total["pb"], total["gn"])
    point = (fa - fb) if (fa is not None and fb is not None) else None
    strata_families = _strata_map(counts.keys(), strata)
    rng = random.Random(seed)
    diffs = []
    na = 0
    for _ in range(iterations):
        ta = pa = tb = pb = gn = 0
        for fam in _resample_families(rng, strata_families):
            c = counts[fam]
            ta += c["ta"]
            pa += c["pa"]
            tb += c["tb"]
            pb += c["pb"]
            gn += c["gn"]
        ra, rb = _f1(ta, pa, gn), _f1(tb, pb, gn)
        if ra is None or rb is None:
            na += 1
        else:
            diffs.append(ra - rb)
    out = {"method": "stratified_family_cluster_percentile",
           "iterations": iterations, "valid_iterations": len(diffs),
           "na_iterations": na, "seed": seed, "alpha": alpha,
           "n_families": len(counts), "n_products": len(products),
           "strata": {s: len(fams) for s, fams in strata_families.items()},
           "point_diff": point}
    out.update(_interval(diffs, alpha))
    return out


def _rate(events, denom):
    return events / denom if denom > 0 else None


def unsafe_rate_diff_ci(counts_a, counts_b, families=None, strata=None,
                        iterations=1000, seed=20261212, alpha=0.05):
    """Cluster bootstrap for unsafe release rate difference (A - B)."""
    def unpack(v):
        if isinstance(v, dict):
            return int(v.get("unsafe", v.get("events", 0))), int(v.get("denom", 0))
        return int(v[0]), int(v[1])

    events = {}
    for arm, counts in (("a", counts_a), ("b", counts_b)):
        for pid, v in (counts or {}).items():
            ev, den = unpack(v)
            fam = families.get(pid, pid) if families else pid
            slot = events.setdefault(fam, {"ea": 0, "na": 0, "eb": 0, "nb": 0})
            slot["e" + arm] += ev
            slot["n" + arm] += den
    if not events:
        return {"method": "stratified_family_cluster_percentile",
                "iterations": iterations, "valid_iterations": 0,
                "na_iterations": iterations, "seed": seed, "alpha": alpha,
                "n_families": 0, "strata": {}, "point_diff": None,
                "diff_ci": [None, None], "one_sided_lower": None,
                "one_sided_upper": None}
    total = {"ea": 0, "na": 0, "eb": 0, "nb": 0}
    for c in events.values():
        for k in total:
            total[k] += c[k]
    ra, rb = _rate(total["ea"], total["na"]), _rate(total["eb"], total["nb"])
    point = (ra - rb) if (ra is not None and rb is not None) else None
    strata_families = _strata_map(events.keys(), strata)
    rng = random.Random(seed)
    diffs = []
    na = 0
    for _ in range(iterations):
        ea = den_a = eb = den_b = 0
        for fam in _resample_families(rng, strata_families):
            c = events[fam]
            ea += c["ea"]
            den_a += c["na"]
            eb += c["eb"]
            den_b += c["nb"]
        ra_s, rb_s = _rate(ea, den_a), _rate(eb, den_b)
        if ra_s is None or rb_s is None:
            na += 1
        else:
            diffs.append(ra_s - rb_s)
    out = {"method": "stratified_family_cluster_percentile",
           "iterations": iterations, "valid_iterations": len(diffs),
           "na_iterations": na, "seed": seed, "alpha": alpha,
           "n_families": len(events),
           "strata": {s: len(fams) for s, fams in strata_families.items()},
           "point_diff": point}
    out.update(_interval(diffs, alpha))
    return out


def relative_risk_reduction(counts_a, counts_b):
    """Relative risk reduction (A - B) / A; None when A risk is 0 or undefined."""
    def totals(counts):
        ev = den = 0
        for v in (counts or {}).values():
            if isinstance(v, dict):
                ev += int(v.get("unsafe", v.get("events", 0)))
                den += int(v.get("denom", 0))
            else:
                ev += int(v[0])
                den += int(v[1])
        return ev, den
    ea, da = totals(counts_a)
    eb, db = totals(counts_b)
    ra, rb = _rate(ea, da), _rate(eb, db)
    if ra is None or rb is None or ra == 0:
        return None
    return (ra - rb) / ra


def non_inferiority_ok(lower_bound, margin):
    """One-sided conservative lower bound must clear -margin (protocol gate)."""
    if lower_bound is None:
        return None
    return lower_bound >= -margin
