"""E02-F T10 deterministic evidence gate: binding + semantic checks (no model calls)."""
import hashlib
import re
from decimal import Decimal, InvalidOperation

try:
    from contract_validator import validate_record
    from ontology import DIMENSION_BY_UNIT, convert, normalize_fact, semantic_proposition_key, validate_typed_value
except ImportError:
    from e02.src.contract_validator import validate_record
    from e02.src.ontology import DIMENSION_BY_UNIT, convert, normalize_fact, semantic_proposition_key, validate_typed_value

CLAIM_ATTRS = {"food.sugar_claim", "food.fat_claim", "food.caffeine_claim",
               "food.lactose_claim", "food.dietary_claim"}
DAIRY_TOKENS = ("cream", "butter", "cheese", "casein", "whey", "lactose", "yogurt")


def _window(raw, start, end, before=40, after=40):
    lo = start - before
    if 0 > lo:
        lo = 0
    return raw[lo:end + after]


def _decimal_or_none(value):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() else None


def gate_facts(facts, evidence_records, source_records, subjects=None, attrs=None):
    ev_by_id = {e["evidence_id"]: e for e in evidence_records}
    src_by_id = {s["source_id"]: s for s in source_records}
    subj_by_id = {s["subject_id"]: s for s in subjects} if subjects is not None else None
    kept = []
    rejected = []
    seen_keys = set()
    for fact in facts:
        reasons = []
        codes = validate_record(fact, "candidate_fact")
        if codes:
            reasons.append("T04:" + ",".join(sorted(set(codes))))
        for evid in fact.get("evidence_ids") or []:
            ev = ev_by_id.get(evid)
            if ev is None:
                reasons.append("EVIDENCE_MISSING")
                continue
            src = src_by_id.get(ev.get("source_id"))
            if src is None:
                reasons.append("SOURCE_MISSING")
                continue
            if src["product_id"] != fact.get("product_id"):
                reasons.append("PRODUCT_MISMATCH")
            if ev.get("source_sha256") != src["sha256"]:
                reasons.append("SOURCE_SHA_MISMATCH")
            if hashlib.sha256(src["raw_text"].encode("utf-8")).hexdigest() != src["sha256"]:
                reasons.append("SOURCE_SHA_RECOMPUTE_MISMATCH")
            start, end = ev.get("start"), ev.get("end")
            span_ok = (isinstance(start, int) and not isinstance(start, bool)
                       and isinstance(end, int) and not isinstance(end, bool)
                       and start >= 0 and (end - start) > 0)
            if not span_ok:
                reasons.append("SPAN_TYPE")
            elif src["raw_text"][start:end] != ev.get("quote"):
                reasons.append("QUOTE_MISMATCH")
            if span_ok:
                window = _window(src["raw_text"], start, end).lower()
                before = src["raw_text"][max(0, start - 30):start].lower()
                attr = fact.get("attribute_id")
                if attr in CLAIM_ATTRS and fact.get("normalized_value") is not None:
                    reasons.append("CLAIM_AS_QUANTITY")
                if attr == "food.sodium" and "caseinate" in window:
                    reasons.append("SODIUM_NOT_QUANTITY")
                if attr == "food.volume" and re.search(r"\badd\b.{0,25}\bwater\b", window, re.S):
                    reasons.append("PREPARATION_VOLUME")
                if attr == "food.flavor" and fact.get("normalized_value") is not None:
                    reasons.append("FLAVOR_AS_MASS")
                if attr == "food.milk_ingredient" and "coconut" in window:
                    if not any(tok in window for tok in DAIRY_TOKENS):
                        reasons.append("MILK_SOURCE_UNRESOLVED")
                if attr in CLAIM_ATTRS:
                    _cval = fact.get("value") if isinstance(fact.get("value"), dict) else {}
                    _ccanon = str(_cval.get("canonical_id") or _cval.get("entity_id") or "").lower()
                    _ctoks = [t for t in re.sub(r"[^a-z0-9]+", " ", _ccanon).split() if t]
                    _cpos = window.find(_ctoks[0]) if _ctoks else -1
                    _cseg = window if _cpos == -1 else window[:_cpos]
                    _cstart = max(_cseg.rfind(c) for c in ",.;)\n[]")
                    _cseg = _cseg[_cstart + 1:] if _cstart >= 0 else _cseg
                    if "does not contain" in _cseg or "不含" in _cseg:
                        reasons.append("NEGATED_CLAIM")
                _gval = fact.get("value") if isinstance(fact.get("value"), dict) else {}
                _gcanon = _gval.get("canonical_id") or _gval.get("entity_id") or ""
                if _gval.get("type") in ("ENUM", "ENTITY_REF") and _gcanon:
                    _gtoks = [t for t in re.sub(r"[^a-z0-9]+", " ", str(_gcanon).lower()).split() if t]
                    _gpos = window.find(_gtoks[0]) if _gtoks else -1
                    if _gpos >= 0:
                        _pre = window[:_gpos]
                        _seg_start = max(_pre.rfind(c) for c in ",.;)\n[]")
                        _seg = _pre[_seg_start + 1:] if _seg_start >= 0 else _pre
                        _seg_toks = [t for t in re.sub(r"[^a-z0-9']+", " ", _seg.lower()).split() if t]
                        _meas_idx = [i for i, t in enumerate(_seg_toks)
                                     if re.fullmatch(r"\d+(?:\.\d+)?(?:g|ml|mg|kg|l|oz|pcs|ct)", t)]
                        if _meas_idx:
                            _seg_toks = _seg_toks[_meas_idx[-1] + 1:]
                        if _seg_toks and re.search(r"\b(not|no|never|without)\b", " ".join(_seg_toks[-4:])):
                            reasons.append("NEGATED_CLAIM")
                _eff = fact.get("normalized_value")
                if _eff is None and isinstance(fact.get("value"), dict) and fact["value"].get("type") == "DECIMAL":
                    _eff = fact["value"].get("decimal")
                if _eff is not None:
                    _nm = re.search(r"(\d+(?:\.\d+)?)\s*([A-Za-z%]+)?", ev.get("quote") or "")
                    if _nm is not None:
                        _qn = Decimal(_nm.group(1))
                        _qu_raw = _nm.group(2)
                        _expected = None
                        _mp = re.search(r"(\d+)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*([A-Za-z%]+)", ev.get("quote") or "")
                        if _mp is not None:
                            _qn = Decimal(_mp.group(1)) * Decimal(_mp.group(2))
                            _qu_raw = _mp.group(3)
                        if _qu_raw:
                            _unit_norm = {"ml": "mL", "l": "L", "kj": "kJ"}.get(_qu_raw.lower(), _qu_raw)
                            _dim = DIMENSION_BY_UNIT.get(_unit_norm)
                            if _dim and fact.get("unit"):
                                _conv, _r = convert(str(_qn), _unit_norm, fact["unit"], _dim)
                                _expected = Decimal(_conv) if _conv is not None else None
                        else:
                            _expected = _qn
                        if _expected is not None and _expected != Decimal(str(_eff)):
                            reasons.append("VALUE_UNSUPPORTED")
                    _kw_map = {"food.protein": ("protein",), "food.carbohydrate": ("carbohydrate", "carb"),
                               "food.total_sugars": ("sugar",), "food.added_sugars": ("added sugar",),
                               "food.sodium": ("sodium",), "food.energy": ("energy", "kcal", "kj"),
                               "food.dietary_fiber": ("fiber", "fibre")}
                    _kws = _kw_map.get(attr)
                    if _kws and not any(_k in (ev.get("quote") or "").lower() for _k in _kws):
                        reasons.append("VALUE_UNSUPPORTED")
        if subj_by_id is not None:
            subj = subj_by_id.get(fact.get("subject_id"))
            if subj is None:
                reasons.append("SUBJECT_UNKNOWN")
            elif subj["product_id"] != fact.get("product_id"):
                reasons.append("SUBJECT_PRODUCT_MISMATCH")
            elif subj.get("subject_kind") != fact.get("subject_kind"):
                reasons.append("SUBJECT_KIND_MISMATCH")
        if attrs is not None and validate_typed_value(fact, attrs):
            reasons.append("ONTOLOGY_TYPE_MISMATCH")
        if normalize_fact(fact, attrs).get("_value_conflict"):
            reasons.append("VALUE_CONFLICT")
        if attrs is not None and normalize_fact(fact).get("normalized_value") is not None:
            rec = attrs.get(fact.get("attribute_id")) or {}
            dim = rec.get("dimension")
            unit = fact.get("unit")
            if dim not in (None, "NONE", "UNKNOWN") and unit:
                if DIMENSION_BY_UNIT.get(unit) != dim:
                    reasons.append("UNIT_DIMENSION_MISMATCH")
        pass  # dedup runs after per-candidate validation (NF06/NF07): invalid candidates never claim a proposition
        if reasons:
            rejected.append({"fact_id": fact.get("fact_id"),
                             "candidate_id": fact.get("candidate_id"),
                             "reasons": sorted(set(reasons))})
        else:
            kept.append(fact)
    _seen_prop = {}
    _deduped = []
    for f in kept:
        _pk = semantic_proposition_key(f, attrs)
        if _pk in _seen_prop:
            _primary = _seen_prop[_pk]
            _eids = _primary.setdefault("evidence_ids", [])
            for _eid in f.get("evidence_ids") or []:
                if _eid not in _eids:
                    _eids.append(_eid)
            _links = _primary.setdefault("evidence_links", [])
            _known = {l.get("evidence_id") for l in _links}
            for _l in f.get("evidence_links") or []:
                if _l.get("evidence_id") not in _known:
                    _links.append(dict(_l))
            if f.get("candidate_id"):
                _primary.setdefault("duplicate_candidate_ids", []).append(f["candidate_id"])
            rejected.append({"fact_id": f.get("fact_id"),
                             "candidate_id": f.get("candidate_id"),
                             "reasons": ["DUPLICATE_FACT"]})
        else:
            _seen_prop[_pk] = f
            _deduped.append(f)
    kept = _deduped
    groups = {}
    for f in kept:
        _nf = normalize_fact(f)
        if f.get("status") == "ASSERTED" and _nf.get("normalized_value") is not None:
            _b = f.get("basis") or {}
            key = (f["product_id"], f["subject_id"], f["attribute_id"],
                   _b.get("kind"), str(_b.get("quantity")), _b.get("unit"),
                   f.get("product_state"))
            groups.setdefault(key, []).append(f)
    conflict_members = []
    for key, members in groups.items():
        values = {_decimal_or_none(normalize_fact(f)["normalized_value"]) for f in members}
        values.discard(None)
        if len(values) > 1:
            conflict_members.extend(members)
    if conflict_members:
        _drop = {id(f) for f in conflict_members}
        kept = [f for f in kept if id(f) not in _drop]
        for f in conflict_members:
            rejected.append({"fact_id": f.get("fact_id"),
                             "candidate_id": f.get("candidate_id"),
                             "reasons": ["CONFLICT_VALUE"]})
    return kept, rejected


def gate_tiers(facts, evidence_records, source_records, subjects=None, attrs=None):
    kept, rejected = gate_facts(facts, evidence_records, source_records,
                                subjects=subjects, attrs=attrs)
    ev_by_id = {e["evidence_id"]: e for e in evidence_records}
    src_by_id = {s["source_id"]: s for s in source_records}
    publish = []
    review = []
    for fact in kept:
        reasons = []
        if fact.get("status") != "ASSERTED":
            reasons.append("NOT_ASSERTED")
        ev_ids = fact.get("evidence_ids") or []
        ev = ev_by_id.get(ev_ids[0]) if ev_ids else None
        if ev is not None:
            src = src_by_id.get(ev.get("source_id"))
            if src is not None and isinstance(ev.get("start"), int):
                window = _window(src["raw_text"], ev["start"], ev["end"]).lower()
                basis = fact.get("basis") or {}
                if "per 100" in window and basis.get("kind") != "PER_100G_OR_100ML":
                    reasons.append("BASIS_CONTEXT_AMBIGUOUS")
                if "per serving" in window and basis.get("kind") == "PER_100G_OR_100ML":
                    reasons.append("BASIS_CONTEXT_AMBIGUOUS")
                if basis.get("kind") == "PER_SERVING" and not re.search(r"per serving|serving|份", window):
                    reasons.append("BASIS_UNSUPPORTED")
                if fact.get("normalized_value") is not None and re.search(r"\d", ev.get("quote") or "") is None:
                    reasons.append("NUMERIC_SUPPORT_UNPARSEABLE")
                if re.search(r"also available in|also comes in|also sold as|other (flavors|flavours|variants)", window):
                    reasons.append("VARIANT_CONTEXT_AMBIGUOUS")
                _val = fact.get("value") if isinstance(fact.get("value"), dict) else {}
                _canon = _val.get("canonical_id") or _val.get("entity_id") or ""
                if _val.get("type") in ("ENUM", "ENTITY_REF") and _canon:
                    _win_tokens = {t for t in re.sub(r"[^a-z0-9]+", " ", window.lower()).split() if t}
                    _canon_tokens = {t for t in re.sub(r"[^a-z0-9]+", " ", str(_canon).lower()).split() if t}
                    if not _canon_tokens or not _canon_tokens.issubset(_win_tokens):
                        reasons.append("SEMANTIC_SUPPORT_UNVERIFIED")
        if reasons:
            review.append({"fact": fact, "reasons": sorted(set(reasons))})
        else:
            publish.append(fact)
    return {"publish": publish, "review": review, "block": rejected}
