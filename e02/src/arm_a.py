"""E02-F T07 Arm A rule baseline extractor (fixed DEV dictionary v1)."""
import hashlib
import re
from decimal import Decimal

try:
    from ontology import convert
except ImportError:
    from e02.src.ontology import convert

RULESET_VERSION = "arm-a-rules-v1"
IMPORT_RECORDED_TIME = "2026-12-12T00:00:00Z"
ALLF = ("title", "description", "specifications")

_UNIT_NORM = {"g": "g", "kg": "kg", "mg": "mg", "ml": "mL", "l": "L",
              "kcal": "kcal", "kj": "kJ"}

# (attribute_id, fields, regex with named groups value/unit)
NUMERIC_RULES = [
    ("food.net_mass", ALLF, r"(?:net weight|net mass|net content|khối lượng tịnh|khối lượng|净含量|净重)[^0-9]{0,20}(\d+(?:\.\d+)?)\s*(g|kg|mg)"),
    ("food.net_mass", ("title",), r"(\d+(?:\.\d+)?)\s*(g|kg)\s*$"),
    ("food.net_mass", ALLF, r"(\d+)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(g|kg|mg)", "multipack"),
    ("food.net_mass", ("title",), r"(\d+(?:\.\d+)?)\s*(g|kg|mg)\b"),
    ("food.volume", ALLF, r"(\d+)\s*[x×*]\s*(\d+(?:\.\d+)?)\s*(mL|L)", "multipack"),
    ("food.volume", ALLF, r"(?:net volume|volume)[^0-9]{0,20}(\d+(?:\.\d+)?)\s*(mL|L)",),
    ("food.volume", ("title",), r"(\d+(?:\.\d+)?)\s*(mL|L)\s*$"),
    ("food.volume", ("title",), r"(\d+(?:\.\d+)?)\s*(mL|L)\b"),
    ("food.net_count", ALLF, r"(\d+)\s*[x×*]\s*\d+(?:\.\d+)?\s*(g|kg|mg|mL|L)"),
    ("food.net_count", ALLF, r"(\d+)\s*(pcs|pieces|ct|ea)\b"),
    ("food.net_count", ALLF, r"(\d+)\s*tea bags"),
    ("food.energy", ALLF, r"(?:energy|热量)[^0-9]{0,25}(\d+(?:\.\d+)?)\s*(kcal|kJ)"),
    ("food.energy", ("specifications", "description"), r"(\d+(?:\.\d+)?)\s*(kcal|kJ)\b"),
    ("food.protein", ALLF, r"protein[^0-9]{0,25}(\d+(?:\.\d+)?)\s*g"),
    ("food.total_fat", ALLF, r"total fat[^0-9]{0,25}(\d+(?:\.\d+)?)\s*g"),
    ("food.carbohydrate", ALLF, r"(?:total carbohydrate|carbohydrate)[^0-9]{0,25}(\d+(?:\.\d+)?)\s*g"),
    ("food.total_sugars", ALLF, r"total sugars?[^0-9]{0,25}(\d+(?:\.\d+)?)\s*g"),
    ("food.added_sugars", ALLF, r"added sugars?[^0-9]{0,25}(\d+(?:\.\d+)?)\s*g"),
    ("food.sodium", ALLF, r"sodium[^0-9]{0,25}(\d+(?:\.\d+)?)\s*(mg|g)"),
    ("food.caffeine_content", ALLF, r"caffeine[^0-9]{0,25}(\d+(?:\.\d+)?)\s*mg"),
    ("food.salt_content", ALLF, r"salt[^0-9]{0,20}(\d+(?:\.\d+)?)\s*g"),
    ("food.lactose", ALLF, r"lactose[^0-9]{0,25}(\d+(?:\.\d+)?)\s*g"),
    ("food.serving_size", ALLF, r"(?:serving size|per serving)[^0-9]{0,20}(\d+(?:\.\d+)?)\s*(g|mL)"),
]

CLAIM_RULES = {
    "food.sugar_claim": (ALLF, [r"sugar\s*free", r"no added sugar", r"unsweetened", "无糖", "低糖"]),
    "food.fat_claim": (ALLF, [r"low\s*fat", r"fat\s*free", r"trans\s*fat\s*free", "低脂"]),
    "food.caffeine_claim": (ALLF, [r"caffeine\s*free", r"decaffeinated"]),
    "food.lactose_claim": (ALLF, [r"lactose\s*free", "无乳糖"]),
    "food.dietary_claim": (ALLF, [r"\bhalal\b", r"\bkosher\b", r"gluten\s*free", r"\bvegan\b"]),
    "food.ingredients": (ALLF, [r"ingredients?\b", r"thành phần\s*[:：]", r"配料\s*[:：]"]),
    "food.allergen_statement": (ALLF, [r"(contains|may contain|allergen)"]),
    "food.storage_conditions": (ALLF, [r"store in", r"store at", r"room temperature", r"keep refrigerated", r"refrigerate", r"storage", "bảo quản", "không trữ đông", r"do not freeze", "冷藏", "储存"]),
    "food.shelf_life": (ALLF, [r"(shelf life|best before|expiry|保质期|有效期)"]),
    "food.origin_country": (ALLF, [r"made in\b", r"product of\b", r"country of origin", r"place of origin", r"country_origin", "xuất xứ", "原产"]),
    "food.manufacturer": (ALLF, [r"manufactured by", r"made by", "生产商", "制造商"]),
    "food.flavor": (ALLF, [r"flavour?", "口味", "风味",
                           r"strawberry|chocolate|vanilla|coffee|mango|lemon|grape|apple|banana|cheese|curry|matcha|caramel|coconut|taro|melon|peach|orange|lychee|pandan"]),
    "food.milk_flavor": (ALLF, [r"milk\s*flavou?r", "牛奶味"]),
    "food.pungency": (ALLF, [r"spicy", "辣"]),
    "food.live_cultures": (ALLF, [r"live cultures?", r"lactobacillus"]),
    "food.carbonation": (("title", "description"), [r"carbonated", r"sparkling", "碳酸"]),
    "food.oil_type": (ALLF, [r"olive oil", r"coconut oil", "橄榄油", "椰子油"]),
    "food.grain_type": (ALLF, [r"brown rice", r"jasmine rice", r"glutinous rice", r"cargo rice", r"red rice", "糙米", "燕麦", r"oatmeal", "gạo", "yến mạch"]),
    "food.sweetener_type": (ALLF, [r"stevia", r"sucralose", r"aspartame", "甜菊糖"]),
    "food.key_ingredient": (ALLF, [r"100%\s*[A-Za-z]+", r"made from", r"handpicked", r"finest", r"select blend", r"soaked in"]),
    "food.form": (ALLF, [r"powder", r"liquid", r"flour", r"beverage", r"cereal\s*bar", r"capsule", "粉末", "液体"]),
    "food.packaging_type": (ALLF, [r"bottle", r"\bbox\b", r"carton", r"sachet", r"packet", r"canister", r"jar\b", r"pouch", "瓶装", "罐装", "盒装"]),
    "food.preparation_method": (ALLF, [r"brew", r"brewing", "冲泡", "烹调", r"cooking instructions", r"\bboil\b", r"\bsimmer\b", r"ready to eat", r"ready-to-eat", "nấu", "hòa tan", "dùng trực tiếp", r"microwave-ready", "需要炒"]),
}

DEFAULT_UNIT = {
    "food.protein": "g", "food.total_fat": "g", "food.carbohydrate": "g",
    "food.total_sugars": "g", "food.added_sugars": "g",
    "food.caffeine_content": "mg", "food.salt_content": "g", "food.lactose": "g",
}
COUNT_UNITS = {"pcs", "pieces", "ct", "bag", "bags"}


def _basis_for(text, m):
    lo = m.start() - 40
    if 0 > lo:
        lo = 0
    window = text[lo:m.end() + 40].lower()
    if "100ml" in window or "per 100 ml" in window:
        return {"kind": "PER_100G_OR_100ML", "quantity": "100", "unit": "mL"}
    if "100g" in window or "per 100 g" in window:
        return {"kind": "PER_100G_OR_100ML", "quantity": "100", "unit": "g"}
    if "per serving" in window:
        return {"kind": "PER_SERVING", "quantity": "1", "unit": "serving"}
    return {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"}


def _ids(product_id, kind, key_text):
    digest = hashlib.sha256(key_text.encode("utf-8")).hexdigest()
    return ("FA-" if kind == "fact" else "EVA-") + digest[:16 if kind == "fact" else 12]


class _FakeMatch:
    def __init__(self, text, start, end):
        self._text = text
        self._start = start
        self._end = end

    def group(self, index=0):
        return self._text if index == 0 else None

    def start(self):
        return self._start

    def end(self):
        return self._end


CLAIM_ENUM_ATTRS = {"food.sugar_claim", "food.fat_claim", "food.caffeine_claim",
                    "food.lactose_claim", "food.dietary_claim",
                    "food.flavor", "food.milk_flavor", "food.form"}


FLAVOR_TOKENS = {"strawberry", "chocolate", "vanilla", "coffee", "mango", "lemon",
                 "grape", "apple", "banana", "cheese", "curry", "matcha",
                 "caramel", "coconut", "taro", "melon", "peach", "orange",
                 "lychee", "pandan"}


def _claim_value(attr_id, match):
    text = match.group(0)
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "present"
    if attr_id in ("food.flavor", "food.milk_flavor") and slug not in FLAVOR_TOKENS:
        return {"type": "TEXT", "text": text}
    if attr_id in CLAIM_ENUM_ATTRS:
        return {"type": "ENUM", "canonical_id": slug}
    return {"type": "TEXT", "text": text}


def extract_facts(snapshot, attrs, brand_lexicon=None):
    by_field = {}
    for rec in snapshot.get("source_records", []):
        by_field[(rec["product_id"], rec["source_field"])] = rec
    facts = []
    evidence = []
    seen = set()
    brand_index = {}
    if brand_lexicon:
        for name in brand_lexicon:
            parts = re.findall(r"[a-z0-9]+", str(name).lower())
            if parts:
                brand_index.setdefault(parts[0], []).append(str(name))

    def emit(pid, field, attr_id, match, normalized, unit_out, reasons, value=None,
             assertion_kind="SOURCE", derivation_ref=None):
        key = (pid, attr_id, field)
        if key in seen:
            return
        seen.add(key)
        srec = by_field[(pid, field)]
        quote = match.group(0)
        evid = _ids(pid, "evidence", "%s|%s|%d|%d|%s" % (pid, field, match.start(), match.end(), quote))
        evidence.append({
            "schema_version": "e02-draft-0.1",
            "created_version": RULESET_VERSION,
            "recorded_time": IMPORT_RECORDED_TIME,
            "source_ref": "snapshot:%s" % pid,
            "evidence_id": evid,
            "source_id": srec["source_id"],
            "source_sha256": srec["sha256"],
            "start": match.start(),
            "end": match.end(),
            "quote": quote,
            "context_refs": [],
            "discovery_method": "arm_a:" + RULESET_VERSION,
            "source_group": "snapshot",
        })
        _basis = _basis_for(srec["raw_text"], match)
        _cand = _ids(pid, "candidate", "%s|%s|%s" % (pid, attr_id, evid))
        _sem_body = __import__("json").dumps(
            [pid, "%s:PRODUCT" % pid, attr_id, _basis, value, normalized, "UNKNOWN"],
            sort_keys=True, ensure_ascii=False, default=str)
        _sem = __import__("hashlib").sha256(_sem_body.encode("utf-8")).hexdigest()[:16]
        complete_typed = value is not None and value.get("type") != "TEXT"
        status = "ASSERTED" if normalized is not None or complete_typed else "PARTIAL"
        facts.append({
            "schema_version": "e02-draft-0.1",
            "created_version": RULESET_VERSION,
            "recorded_time": IMPORT_RECORDED_TIME,
            "source_ref": "snapshot:%s" % pid,
            "fact_id": _ids(pid, "fact", "%s|%s|%s|%d|%d|%s" % (pid, attr_id, field, match.start(), match.end(), quote)),
            "candidate_id": _cand,
            "semantic_fact_key": _sem,
            "product_id": pid,
            "subject_id": "%s:PRODUCT" % pid,
            "subject_kind": "PRODUCT",
            "attribute_id": attr_id,
            "attribute_version": (attrs.get(attr_id) or {}).get("version"),
            "raw_value": quote,
            "normalized_value": normalized,
            "unit": unit_out,
            "basis": _basis,
            "product_state": "UNKNOWN",
            "qualifier": "EXACT",
            "assertion_kind": assertion_kind,
            "evidence_ids": [evid],
            "derivation_ref": derivation_ref,
            "source_assertor": "arm_a",
            "valid_time": None,
            "status": status,
            "unknown_reasons": [] if status == "ASSERTED" else (reasons or ["PARTIAL_TYPED_VALUE"]),
            "value": value,
            "evidence_links": [{"evidence_id": evid, "relation": "SUPPORTS"}],
        })

    for product in snapshot.get("products", []):
        pid = product["product_id"]
        for rule in NUMERIC_RULES:
            attr_id, fields, pat = rule[0], rule[1], rule[2]
            mode = rule[3] if len(rule) > 3 else None
            if attr_id not in attrs:
                continue
            rx = re.compile(pat, re.IGNORECASE)
            for field in fields:
                srec = by_field.get((pid, field))
                if srec is None:
                    continue
                m = rx.search(srec["raw_text"])
                if m is None or (pid, attr_id, field) in seen:
                    continue
                if mode == "multipack":
                    total = str(Decimal(m.group(1)) * Decimal(m.group(2)))
                    unit_norm = _UNIT_NORM.get(m.group(3).lower(), m.group(3))
                    canonical_mp = attrs[attr_id].get("canonical_unit")
                    conv_mp, reason_mp = (convert(total, unit_norm, canonical_mp,
                                                  attrs[attr_id].get("dimension"))
                                          if canonical_mp else (None, "NO_CANONICAL_UNIT"))
                    _mp_ref = "multipack:%s x %s %s = %s %s" % (
                        m.group(1), m.group(2), m.group(3), conv_mp, canonical_mp)
                    emit(pid, field, attr_id, m, conv_mp, canonical_mp,
                         [] if conv_mp else [reason_mp or "UNIT_UNKNOWN"],
                         value={"type": "DECIMAL", "decimal": conv_mp} if conv_mp else None,
                         assertion_kind="COMPUTED", derivation_ref=_mp_ref)
                    continue
                value = m.group(1)
                unit_raw = m.group(2) if m.lastindex and m.lastindex >= 2 else None
                if attr_id == "food.net_count":
                    normalized = value
                    unit_out = attrs[attr_id].get("canonical_unit") or "items"
                    emit(pid, field, attr_id, m, normalized, unit_out, [],
                         value={"type": "DECIMAL", "decimal": normalized})
                    continue
                unit_norm = _UNIT_NORM.get((unit_raw or "").lower(), unit_raw or DEFAULT_UNIT.get(attr_id, ""))
                canonical = attrs[attr_id].get("canonical_unit")
                dimension = attrs[attr_id].get("dimension")
                if canonical:
                    conv, reason = convert(value, unit_norm, canonical, dimension)
                else:
                    conv, reason = None, "NO_CANONICAL_UNIT"
                emit(pid, field, attr_id, m, conv, canonical, [] if conv else [reason or "UNIT_UNKNOWN"],
                     value={"type": "DECIMAL", "decimal": conv} if conv else None)
        for attr_id, (fields, patterns) in CLAIM_RULES.items():
            if attr_id not in attrs:
                continue
            for field in fields:
                srec = by_field.get((pid, field))
                if srec is None:
                    continue
                for pat in patterns:
                    m = re.search(pat, srec["raw_text"], re.IGNORECASE)
                    if m is not None:
                        emit(pid, field, attr_id, m, None, None, ["CLAIM_TEXT_ONLY"],
                             value=_claim_value(attr_id, m))
                        break
        if brand_lexicon and "food.brand" in attrs:
            found_brand = None
            for field in ("title", "description"):
                srec = by_field.get((pid, field))
                if srec is None:
                    continue
                text = srec["raw_text"]
                low = text.lower()
                candidates = []
                for tok in re.findall(r"[a-z0-9]+", low):
                    for nm in brand_index.get(tok, []):
                        idx = low.find(nm.lower())
                        if idx >= 0:
                            candidates.append((len(nm), -idx, nm, field, idx))
                if candidates:
                    candidates.sort(reverse=True)
                    _ln, _ni, nm, fld, idx = candidates[0]
                    found_brand = (fld, _FakeMatch(text[idx:idx + len(nm)], idx, idx + len(nm)))
                    break
            if found_brand is not None:
                emit(pid, found_brand[0], "food.brand", found_brand[1], None, None, [],
                     value={"type": "ENTITY_REF", "entity_type": "BRAND",
                            "entity_id": found_brand[1].group(0)})
    facts.sort(key=lambda f: (f["product_id"], f["attribute_id"], f["fact_id"]))
    evidence.sort(key=lambda e: e["evidence_id"])
    by_attr = {}
    for f in facts:
        by_attr[f["attribute_id"]] = by_attr.get(f["attribute_id"], 0) + 1
    log = {
        "ruleset_version": RULESET_VERSION,
        "total_facts": len(facts),
        "facts_by_attribute": by_attr,
        "partial_count": sum(1 for f in facts if f["status"] == "PARTIAL"),
    }
    return facts, evidence, log