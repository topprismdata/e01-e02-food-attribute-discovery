"""E02-F T08 Arm B/C model adapters (local-only, budget-fenced, retry policy)."""
import hashlib
import json
import re

try:
    from contract_validator import validate_record
    from ontology import convert
except ImportError:
    from e02.src.contract_validator import validate_record
    from e02.src.ontology import convert

IMPORT_RECORDED_TIME = "2026-12-12T00:00:00Z"
_UNIT_NORM = {"g": "g", "kg": "kg", "mg": "mg", "ml": "mL", "l": "L",
              "kcal": "kcal", "kj": "kJ", "pcs": "items", "pieces": "items",
              "ct": "items", "bag": "items", "bags": "items"}
_NUM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([A-Za-z%]+)?")


class ArmConfig:
    def __init__(self, arm="B", model_id="LOCAL_DEMO_MODEL",
                 max_input_chars=200000, max_retries=2, view=None):
        self.arm = arm
        self.model_id = model_id
        self.max_input_chars = max_input_chars
        self.max_retries = max_retries
        self.view = view or ("minimal" if arm == "B" else "full")


class LocalCompatProvider:
    """OpenAI-compatible provider restricted to localhost endpoints (T02 local default).

    Non-local base URLs are refused at construction so real product text can
    never leave the machine through this path. Transport is injectable for tests.
    """

    def __init__(self, base_url="http://127.0.0.1:8080/v1", model="local",
                 timeout=180, transport=None):
        from urllib.parse import urlparse
        host = (urlparse(base_url).hostname or "").lower()
        if host not in ("127.0.0.1", "localhost", "::1"):
            raise ValueError("LOCAL_ONLY endpoint required, got host %r" % host)
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.transport = transport or self._http_transport

    def _http_transport(self, url, payload, timeout):
        import urllib.request
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def __call__(self, messages):
        payload = {"model": self.model, "messages": messages, "temperature": 0}
        resp = self.transport(self.base_url + "/chat/completions", payload, self.timeout)
        return resp["choices"][0]["message"]["content"]


class DemoLocalProvider:
    """Deterministic local stub: valid empty extraction, no external calls."""

    def __call__(self, messages):
        return "[]"


def build_messages(texts, attrs, view, subjects=None):
    if view == "minimal":
        view_data = {
            aid: {"value_type": rec.get("value_type"),
                  "canonical_unit": rec.get("canonical_unit"),
                  "dimension": rec.get("dimension")}
            for aid, rec in sorted(attrs.items())
        }
    else:
        view_data = attrs
    instruction = (
        "Extract food attribute facts from the product texts. "
        "Reply with a JSON list of complete fact objects with fields: attribute_id, subject_id, subject_kind, raw_value, normalized_value, unit, basis, product_state, qualifier, assertion_kind, status, derivation_ref, value{type,decimal|canonical_id|text}, evidence{source_field, quote, occurrence}. Choose subject_id only from the provided subjects list; occurrence is the 0-based index of the quote occurrence in that source field. No defaults will be filled for missing fields."
    )
    return [
        {"role": "system", "content": instruction + "\n" + json.dumps(view_data, sort_keys=True, ensure_ascii=False)},
        {"role": "user", "content": json.dumps({"texts": texts, "subjects": subjects or []},
                                               sort_keys=True, ensure_ascii=False)},
    ]


def run_arm(snapshot, attrs, provider, config):
    by_field = {(r["product_id"], r["source_field"]): r for r in snapshot.get("source_records", [])}
    facts = []
    evidence = []
    failures = []
    rejected = []
    raw_outputs = []
    candidate_serial = {}
    calls = 0
    retries = 0
    for product in snapshot.get("products", []):
        pid = product["product_id"]
        texts = {}
        for field in ("title", "description", "specifications"):
            srec = by_field.get((pid, field))
            texts[field] = srec["raw_text"] if srec else ""
        messages = build_messages(
            texts, attrs, config.view,
            subjects=[s for s in snapshot.get("subjects", []) if s.get("product_id") == pid])
        input_chars = len(json.dumps(messages, ensure_ascii=False))
        if input_chars > config.max_input_chars:
            failures.append({"product_id": pid, "reason": "BUDGET_EXCEEDED", "attempts": 0})
            continue
        parsed = None
        attempts = 0
        while True:
            attempts += 1
            calls += 1
            try:
                raw_out = provider(messages)
                raw_outputs.append({"product_id": pid, "attempt": attempts, "raw_out": raw_out})
            except Exception as _exc:
                raw_outputs.append({"product_id": pid, "attempt": attempts,
                                    "raw_out": None, "error": str(_exc)})
                if attempts > config.max_retries:
                    failures.append({"product_id": pid, "reason": "PROVIDER_ERROR", "attempts": attempts})
                    break
                retries += 1
                continue
            try:
                candidate = json.loads(raw_out)
                if not isinstance(candidate, list):
                    raise ValueError("provider output must be a JSON list")
                parsed = candidate
            except Exception:
                if attempts > config.max_retries:
                    failures.append({"product_id": pid, "reason": "PARSE_ERROR", "attempts": attempts})
                    break
                retries += 1
                continue
            break
        if parsed is None:
            continue
        subject_index = {s["subject_id"]: s for s in snapshot.get("subjects", [])}
        REQUIRED_MODEL_FIELDS = ("attribute_id", "subject_id", "subject_kind", "raw_value",
                                 "normalized_value", "unit", "basis", "product_state",
                                 "qualifier", "assertion_kind", "status",
                                 "derivation_ref", "value", "evidence")
        for item in parsed:
            if not isinstance(item, dict):
                rejected.append({"product_id": pid, "reason": "ITEM_NOT_OBJECT"})
                continue
            missing = [f for f in REQUIRED_MODEL_FIELDS if f not in item]
            if missing:
                rejected.append({"product_id": pid, "reason": "MISSING_CONTRACT_FIELD", "missing": missing})
                continue
            attr_id = item.get("attribute_id")
            raw_value = item.get("raw_value")
            if attr_id not in attrs:
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "UNKNOWN_ATTRIBUTE"})
                continue
            subj = subject_index.get(item.get("subject_id"))
            if subj is None or subj.get("product_id") != pid:
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "SUBJECT_UNKNOWN"})
                continue
            if subj.get("subject_kind") != item.get("subject_kind"):
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "SUBJECT_KIND_MISMATCH"})
                continue
            ev_model = item.get("evidence") or {}
            ev_field = ev_model.get("source_field")
            ev_quote = ev_model.get("quote")
            srec = by_field.get((pid, ev_field)) if ev_field else None
            if srec is None or not isinstance(ev_quote, str) or not ev_quote or not isinstance(raw_value, str):
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "UNBOUND_RAW_VALUE"})
                continue
            _occ = ev_model.get("occurrence", 0)
            if "occurrence" not in ev_model and srec["raw_text"].count(ev_quote) != 1:
                _occ = -1
            if isinstance(_occ, bool) or not isinstance(_occ, int) or _occ != abs(_occ):
                _occ = -1
            qidx = -1
            _pos = 0
            if _occ != -1:
                for _ in range(_occ + 1):
                    qidx = srec["raw_text"].find(ev_quote, _pos)
                    if qidx == -1:
                        break
                    _pos = qidx + len(ev_quote)
            if qidx < 0 or raw_value not in srec["raw_text"]:
                rejected.append({"product_id": pid, "attribute_id": attr_id, "reason": "UNBOUND_RAW_VALUE"})
                continue
            start, end = qidx, qidx + len(ev_quote)
            digest = hashlib.sha256(("%s|%s|%d|%d|%s" % (pid, ev_field, start, end, ev_quote)).encode("utf-8")).hexdigest()
            evid = "EV%s-%s" % (config.arm, digest[:12])
            ev_record = {
                "schema_version": "e02-draft-0.1",
                "created_version": config.model_id,
                "recorded_time": IMPORT_RECORDED_TIME,
                "source_ref": "snapshot:%s" % pid,
                "evidence_id": evid,
                "source_id": srec["source_id"],
                "source_sha256": srec["sha256"],
                "start": start,
                "end": end,
                "quote": ev_quote,
                "context_refs": [],
                "discovery_method": "arm_%s:%s" % (config.arm.lower(), config.model_id),
                "source_group": "snapshot",
            }
            _skey = (pid, attr_id, evid)
            _serial = candidate_serial.get(_skey, 0)
            candidate_serial[_skey] = _serial + 1
            _cand = "CAND-%s-%s" % (config.arm, hashlib.sha256(
                ("%s|%s|%s|%d" % (pid, attr_id, evid, _serial)).encode("utf-8")).hexdigest()[:16])
            _sem_body = json.dumps([pid, item.get("subject_id"), attr_id, item.get("basis"),
                                    item.get("value"), item.get("normalized_value"),
                                    item.get("unit"), item.get("qualifier"),
                                    attrs[attr_id].get("version"),
                                    item.get("product_state")],
                                   sort_keys=True, ensure_ascii=False, default=str)
            _sem = hashlib.sha256(_sem_body.encode("utf-8")).hexdigest()[:16]
            status_value = item.get("status")
            fact = {
                "schema_version": "e02-draft-0.1",
                "created_version": config.model_id,
                "recorded_time": IMPORT_RECORDED_TIME,
                "source_ref": "snapshot:%s" % pid,
                "fact_id": "F%s-%s" % (config.arm, hashlib.sha256(
                    ("%s|%s|%s|%s|%s|%d" % (pid, item.get("subject_id"), attr_id,
                                            json.dumps(item.get("basis"), sort_keys=True, default=str),
                                            item.get("normalized_value"), _serial)).encode("utf-8")).hexdigest()[:16]),
                "candidate_id": _cand,
                "semantic_fact_key": _sem,
                "product_id": pid,
                "subject_id": item.get("subject_id"),
                "subject_kind": item.get("subject_kind"),
                "attribute_id": attr_id,
                "attribute_version": attrs[attr_id].get("version"),
                "raw_value": raw_value,
                "normalized_value": item.get("normalized_value"),
                "unit": item.get("unit"),
                "basis": item.get("basis"),
                "product_state": item.get("product_state"),
                "qualifier": item.get("qualifier"),
                "assertion_kind": item.get("assertion_kind"),
                "evidence_ids": [evid],
                "derivation_ref": item.get("derivation_ref"),
                "source_assertor": config.arm,
                "valid_time": None,
                "status": status_value,
                "unknown_reasons": item.get("unknown_reasons") or ([] if status_value == "ASSERTED" else ["MODEL_PARTIAL"]),
                "value": item.get("value"),
                "evidence_links": [{"evidence_id": evid, "relation": "SUPPORTS"}],
            }
            codes = validate_record(fact, "candidate_fact")
            if codes:
                rejected.append({"product_id": pid, "attribute_id": attr_id,
                                 "reason": "T04_INVALID:" + ",".join(sorted(set(codes)))})
                continue
            evidence.append(ev_record)
            facts.append(fact)

    facts.sort(key=lambda f: (f["product_id"], f["attribute_id"], f["fact_id"]))
    evidence.sort(key=lambda e: e["evidence_id"])
    return {
        "facts": facts,
        "evidence": evidence,
        "failures": failures,
        "rejected": rejected,
        "raw_outputs": raw_outputs,
        "log": {"arm": config.arm, "model_id": config.model_id, "view": config.view,
                "provider_calls": calls, "retries": retries},
    }
