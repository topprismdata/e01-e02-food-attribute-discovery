"""E02-F T11 independent scoring: per-predicate max matching, NA rules, abstentions."""
import re
from decimal import Decimal, InvalidOperation

try:
    from contract_validator import validate_record
    from ontology import DIMENSION_BY_UNIT, convert, normalize_fact, scored_attribute_ids
except ImportError:
    from e02.src.contract_validator import validate_record
    from e02.src.ontology import DIMENSION_BY_UNIT, convert, normalize_fact, scored_attribute_ids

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


def _norm_unit(u):
    if not u:
        return None
    return _UNIT_NORM.get(str(u).lower(), u)


def _numeric_equal(fn, fu, gn, gu):
    fu = _norm_unit(fu)
    gu = _norm_unit(gu)
    try:
        fd = Decimal(str(fn))
        gd = Decimal(str(gn))
    except (InvalidOperation, ValueError):
        return False
    if gu is not None and fu is None:
        return False
    if fu is None or gu is None:
        return fd == gd
    if fu == gu:
        return fd == gd
    dim = DIMENSION_BY_UNIT.get(gu) or DIMENSION_BY_UNIT.get(fu)
    if dim is None:
        return False
    conv, err = convert(fd, fu, gu, dim)
    return err is None and conv is not None and Decimal(str(conv)) == gd


def _slug_tokens(s):
    return [t for t in re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).split("-") if t]


def _slug_match(canon, span):
    c = _slug_tokens(canon)
    s = _slug_tokens(span)
    if not c or not s or len(s) > len(c) + 1 or len(c) > len(s):
        return False
    return any(s[i:i + len(c)] == c for i in range(len(s) - len(c) + 1))


def _compatible(fact, gold, attrs):
    if normalize_fact(fact, attrs).get("_value_conflict"):
        return False
    if fact.get("product_id") != gold.get("product_id"):
        return False
    if fact.get("attribute_id") != gold.get("attribute_id"):
        return False
    if gold.get("subject_id") and fact.get("subject_id") != gold.get("subject_id"):
        return False
    if gold.get("qualifier") and fact.get("qualifier") != gold.get("qualifier"):
        return False
    if gold.get("product_state") and fact.get("product_state") != gold.get("product_state"):
        return False
    fb = fact.get("basis") or {}
    gb = gold.get("basis")
    if isinstance(gb, dict):
        if (fb.get("kind"), str(fb.get("quantity")), fb.get("unit")) != (gb.get("kind"), str(gb.get("quantity")), gb.get("unit")):
            return False
    span = gold.get("source_span")
    low = str(span or "").lower()
    if "per 100" in low and fb.get("kind") != "PER_100G_OR_100ML":
        return False
    if "per serving" in low and fb.get("kind") != "PER_SERVING":
        return False
    val = fact.get("value")
    if isinstance(val, dict):
        t = val.get("type")
        if t == "ENUM" and val.get("canonical_id"):
            return _slug_match(val["canonical_id"], span)
        if t == "ENTITY_REF" and val.get("entity_id"):
            return _slug_match(val["entity_id"], span)
        if t == "TEXT":
            return str(val.get("text") or "") == str(span or "")
    raw = fact.get("raw_value")
    fn_norm = fact.get("normalized_value")
    gn_norm = gold.get("normalized_value")
    _eff_fn = fn_norm
    if _eff_fn is None and isinstance(val, dict) and val.get("type") == "DECIMAL":
        _eff_fn = val.get("decimal")
    _typed_dec = val.get("decimal") if isinstance(val, dict) and val.get("type") == "DECIMAL" else None
    if _typed_dec is not None:
        if gn_norm is not None:
            return _numeric_equal(_typed_dec, fact.get("unit"), gn_norm,
                                  gold.get("unit") or _first_number(span)[1])
        _gn2, _gu2 = _first_number(span)
        if _gn2 is None:
            return False
        return _numeric_equal(_typed_dec, fact.get("unit"), _gn2, _gu2)
    if _eff_fn is not None and gn_norm is not None:
        _gu = gold.get("unit") or _first_number(span)[1]
        return _numeric_equal(_eff_fn, fact.get("unit"), gn_norm, _gu)
    if fn_norm is None and raw is not None and span is not None and str(raw) == str(span):
        return True
    gn, gu = _first_number(span)
    if gn is None:
        return False
    if fn_norm is not None:
        if gu is not None and fact.get("unit"):
            dim = DIMENSION_BY_UNIT.get(gu)
            if dim is None:
                return False
            conv, _r = convert(str(gn), gu, fact["unit"], dim)
            if conv is None:
                return False
            return Decimal(conv) == Decimal(str(fn_norm))
        if gu is not None and not fact.get("unit"):
            return False
        return gn == Decimal(str(fn_norm))
    fn, fu = _first_number(raw)
    if fn is None:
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
    def _gold_value_key(row):
        nv = row.get("normalized_value")
        if nv is not None:
            try:
                return ("DEC", str(Decimal(str(nv)).normalize()))
            except (InvalidOperation, ValueError):
                pass  # non-decimal normalized value: fall through to span parsing below
        n, u = _first_number(row.get("source_span"))
        if n is not None:
            if attrs and u:
                rec = attrs.get(row.get("attribute_id")) or {}
                if rec.get("canonical_unit") and rec.get("dimension"):
                    conv, _r = convert(str(n), u, rec["canonical_unit"], rec["dimension"])
                    if conv is not None:
                        return ("DEC", str(Decimal(conv).normalize()))
            return ("NUM", str(n.normalize()), u)
        return ("TXT", str(row.get("source_span") or "").strip().lower())

    def _gold_basis_key(row):
        gb = row.get("basis")
        if isinstance(gb, dict):
            return (gb.get("kind"), str(gb.get("quantity")), gb.get("unit"))
        low = str(row.get("source_span") or "").lower()
        if "per 100" in low:
            return ("PER_100G_OR_100ML", "100", "")
        if "per serving" in low:
            return ("PER_SERVING", "1", "serving")
        return ("PER_PACKAGE", "1", "package")

    units_map = {}
    for r in gold:
        key = (r["product_id"], r["attribute_id"], r.get("subject_id") or "",
               _gold_basis_key(r), _gold_value_key(r))
        units_map.setdefault(key, []).append(r)
    unit_reps = []
    for key in sorted(units_map, key=lambda k: (k[0], k[1], k[2], str(k[3]), str(k[4]))):
        rows_sorted = sorted(units_map[key],
                             key=lambda r: (str(r.get("source_span") or ""), r.get("span_start") or 0))
        unit_reps.append(rows_sorted[0])
    gold_units = len(unit_reps)
    gold_pairs = len({(k[0], k[1]) for k in units_map})
    left_sorted = sorted(asserted, key=lambda f: str(f.get("fact_id") or ""))
    tp = _max_matching_size(left_sorted, unit_reps, attrs)
    precision = tp / len(asserted) if asserted else None
    recall = tp / gold_units if gold_units else None
    if precision is None or recall is None:
        f1 = None
    elif precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * recall / (precision + recall)
    return {
        "tp": tp,
        "gold_pairs": gold_pairs,
        "gold_units": gold_units,
        "asserted_pred": len(asserted),
        "abstentions": abstentions,
        "format_failures": format_failures,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }
