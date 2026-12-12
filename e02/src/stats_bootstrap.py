"""Cluster bootstrap (by product) for demo P/R/F1 confidence intervals."""
import math
import random


def bootstrap_ci(pred_pairs, gold_pairs, iterations=1000, seed=20261212):
    by_pred = {}
    by_gold = {}
    for pid, aid in pred_pairs:
        by_pred.setdefault(pid, set()).add(aid)
    for pid, aid in gold_pairs:
        by_gold.setdefault(pid, set()).add(aid)
    products = sorted(set(by_pred) | set(by_gold))
    if not products:
        return {"iterations": iterations, "seed": seed,
                "precision_ci": [None, None], "recall_ci": [None, None], "f1_ci": [None, None]}
    rng = random.Random(seed)
    ps, rs, fs = [], [], []
    for _ in range(iterations):
        tp = pred_n = gold_n = 0
        for _i in range(len(products)):
            pid = rng.choice(products)
            p = by_pred.get(pid, set())
            g = by_gold.get(pid, set())
            tp += len(p.intersection(g))
            pred_n += len(p)
            gold_n += len(g)
        prec = tp / pred_n if pred_n else 0.0
        rec = tp / gold_n if gold_n else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        ps.append(prec)
        rs.append(rec)
        fs.append(f1)

    def ci(vals):
        ordered = sorted(vals)
        n = len(ordered)
        return [ordered[int(0.025 * n)], ordered[min(n - 1, int(0.975 * n))]]

    return {"iterations": iterations, "seed": seed,
            "precision_ci": ci(ps), "recall_ci": ci(rs), "f1_ci": ci(fs)}


def rare_event_upper(k, n):
    """One-sided 95% upper bound for k events in n trials (alpha=0.05 for all k; None if n==0)."""
    if n == 0:
        return None
    if k == 0:
        return 1 - 0.05 ** (1 / n)
    if k >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        cdf = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k + 1))
        if cdf > 0.05:
            lo = mid
        else:
            hi = mid
    return hi


def _f1_counts(tp, pred_n, gold_n):
    prec = tp / pred_n if pred_n else 0.0
    rec = tp / gold_n if gold_n else 0.0
    if prec + rec == 0:
        return 0.0
    return 2 * prec * rec / (prec + rec)


def _f1_of(pred, gold):
    tp = len(pred.intersection(gold))
    prec = tp / len(pred) if pred else 0.0
    rec = tp / len(gold) if gold else 0.0
    if prec + rec == 0:
        return 0.0
    return 2 * prec * rec / (prec + rec)


def paired_f1_diff_ci(pred_a, pred_b, gold, iterations=1000, seed=20261212):
    by_a, by_b, by_g = {}, {}, {}
    for pid, aid in pred_a:
        by_a.setdefault(pid, set()).add(aid)
    for pid, aid in pred_b:
        by_b.setdefault(pid, set()).add(aid)
    for pid, aid in gold:
        by_g.setdefault(pid, set()).add(aid)
    products = sorted(set(by_a) | set(by_b) | set(by_g))
    point = _f1_of(pred_a, gold) - _f1_of(pred_b, gold)
    if not products:
        return {"iterations": iterations, "seed": seed, "point_diff": point, "diff_ci": [None, None]}
    rng = random.Random(seed)
    diffs = []
    for _ in range(iterations):
        ta = tb = pa = pb = gn = 0
        for _i in range(len(products)):
            pid = rng.choice(products)
            ga = by_g.get(pid, set())
            aa = by_a.get(pid, set())
            bb = by_b.get(pid, set())
            ta += len(aa & ga)
            tb += len(bb & ga)
            pa += len(aa)
            pb += len(bb)
            gn += len(ga)
        diffs.append(_f1_counts(ta, pa, gn) - _f1_counts(tb, pb, gn))
    ordered = sorted(diffs)
    n = len(ordered)
    ci = [ordered[int(0.025 * n)], ordered[min(n - 1, int(0.975 * n))]]
    return {"iterations": iterations, "seed": seed, "point_diff": point, "diff_ci": ci}
