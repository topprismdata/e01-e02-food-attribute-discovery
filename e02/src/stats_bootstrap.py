"""Cluster bootstrap (by product) for demo P/R/F1 confidence intervals."""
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
                "precision_ci": [0.0, 0.0], "recall_ci": [0.0, 0.0], "f1_ci": [0.0, 0.0]}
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
