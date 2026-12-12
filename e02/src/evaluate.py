"""E02-F T11 independent scoring: per-predicate max matching, NA rules, abstentions."""
import re
from decimal import Decimal, InvalidOperation

try:
    from contract_validator import validate_record
    from ontology import convert, scored_attribute_ids
except ImportError:
    from e02.src.contract_validator import validate_record
    from e02.src.ontology import convert, scored_attribute_ids

_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([A-Za-z%]+)?")
_UNIT_NORM = {"g": "g", "kg": "kg", "mg": "mg", "ml": "mL", "l": "L",
              "kcal": "kcal", "kj": "kJ", "pcs": "items", "pieces": "items",
              "ct": "items", "bag": "items", "bags": "items"}


def _first_number(text):
    m = _NUM_RE.search(str(text or ""))
    if not m:
        return None, None
    try:
        value = Decimal(m.group(1))
    except InvalidOperation:
        return None, None
    if not value.is_finite():
        return None, None
    unit = m.group(2)
    return value, (_UNIT_NORM.get(unit.lower(), unit) if unit else None)


def _compatible(fact, gold_row, attrs):
    raw = fact.get("raw_value")
    span = gold_row.get("source_span")
    if raw is not None and span is not None and str(raw) == str(span):
        return True
    fn, fu = _first_number(raw)
    gn, gu = _first_number(span)
    if fn is None or gn is None:
        return False
    if fu is not None and gu is not None and fu != gu:
        if attrs:
            rec = attrs.get(fact.get("attribute_id")) or {}
            canonical = rec.get("canonical_unit")
            dimension = rec.get("dimension")
            if canonical and dimension:
                fc, _r1 = convert(str(fn), fu, canonical, dimension)
                gc, _r2 = convert(str(gn), gu, canonical, dimension)
                if fc is not None and gc is not None:
                    return Decimal(fc) == Decimal(gc)
        return False
    return fn == gn


def _max_matching_size(left, right, attrs):
    match_to_left = {}

    def try_assign(li, seen):
        for ri in range(len(right)):
            if ri in seen:
                continue
            if not _compatible(left[li], right[ri], attrs):
                continue
            seen.add(ri)
            if ri not in match_to_left or try_assign(match_to_left[ri], seen):
                match_to_left[ri] = li
                return True
        return False

    size = 0
    for li in range(len(left)):
        if try_assign(li, set()):
            size += 1
    return size


def _scored_rows(rows, attr_key="attribute_id"):
    by_product = {}
    for r in rows:
        if isinstance(r, dict) and r.get("product_id") and r.get(attr_key):
            by_product.setdefault(r["product_id"], []).append(r)
    out = []
    for pid, items in by_product.items():
        keep = set(scored_attribute_ids([x[attr_key] for x in items]))
        out.extend(x for x in items if x[attr_key] in keep)
    return out


def evaluate_facts(facts, ref_rows, attrs=None):
    valid = []
    format_failures = 0
    for f in facts or []:
        if not isinstance(f, dict) or validate_record(f, "candidate_fact"):
            format_failures += 1
            continue
        valid.append(f)
    valid = _scored_rows(valid)
    gold = _scored_rows([r for r in ref_rows or [] if isinstance(r, dict)])
    asserted = [f for f in valid if f.get("status") == "ASSERTED"]
    abstentions = len(valid) - len(asserted)
    pred_by_pair = {}
    for f in asserted:
        pred_by_pair.setdefault((f["product_id"], f["attribute_id"]), []).append(f)
    gold_by_pair = {}
    for r in gold:
        gold_by_pair.setdefault((r["product_id"], r["attribute_id"]), []).append(r)
    tp = 0
    for pair, left in pred_by_pair.items():
        right = gold_by_pair.get(pair)
        if not right:
            continue
        left_sorted = sorted(left, key=lambda f: str(f.get("fact_id") or ""))
        right_sorted = sorted(right, key=lambda r: (str(r.get("source_span") or ""), r.get("span_start") or 0))
        if _max_matching_size(left_sorted, right_sorted, attrs) >= 1:
            tp += 1
    gold_pairs = len(gold_by_pair)
    precision = tp / len(asserted) if asserted else None
    recall = tp / gold_pairs if gold_pairs else None
    if precision is None or recall is None:
        f1 = None
    elif precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * recall / (precision + recall)
    return {
        "tp": tp,
        "gold_pairs": gold_pairs,
        "asserted_pred": len(asserted),
        "abstentions": abstentions,
        "format_failures": format_failures,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }
