# E02-F T04 Core Contracts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (Native mode, owner-selected for E01 and continued here) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在新命名空间 `D:/projects/e02/` 落地统一事实/证据/本体契约：JSON Schema 文件 + 纯 Python 语义校验器 + 正负控测试，满足 GPT-011 修订与 TC04-01~08。

**Architecture:** `fact_schema.json` 为规范文本（六对象 `$defs` + 共享定义）；`contract_validator.py` 实现结构层最小交集与语义层条件规则，返回错误码列表而不修改输入；一致性测试把 schema 的 required/枚举/类型与校验器期望清单逐项比对，防止双真相源漂移。

**Tech Stack:** Python 3 标准库（json、re、decimal、unittest）；零新增运行时依赖；本机 bash 以 `python3` 运行（D:/projects 下 `python3 -m unittest`）。

**Spec:** `docs/superpowers/specs/2026-12-12-e02-t04-core-contracts-design.md`（GPT-011 APPROVE_WITH_CHANGES 入册版）

## Global Constraints

- 命名空间仅 `D:/projects/e02/`；E01 冻结字节与 GPT 封包目录只读，不得写入。
- `schema_version` 常量值：`e02-draft-0.1`（DEV 后冻结，改版升号）。
- 定量数值：ASCII 十进制字符串正则 `-?(0|[1-9][0-9]*)(\.[0-9]+)?`；解析用 `decimal.Decimal` 且 `is_finite()`；拒绝 NaN/Infinity/bool/JSON number/空串。
- `candidate_facts.status` 闭枚举仅 `ASSERTED`、`PARTIAL`、`UNKNOWN`；`assertion_kind` 仅 `SOURCE`、`COMPUTED`；PUBLISH/BLOCK/REVIEW 禁止出现在 candidate_facts。
- 缺失语义：必要字段为 null 时必须带非空 `unknown_reasons`；根主体 `parent_id=null` 与非计算事实 `derivation_ref=null` 为合法结构。
- 错误码集合：`E_KIND`、`E_SCHEMA_VERSION`、`E_MISSING_FIELD`、`E_TYPE`、`E_DECIMAL`、`E_NULL_WITHOUT_REASON`、`E_ENUM`、`E_SPAN`、`E_QUOTE_LEN`、`E_EVIDENCE_IDS`、`E_SHA_FORMAT`、`E_CONDITIONAL`。
- 本地处理默认（T02）：仅合成/DEV 数据，真实原文禁止外发；校验器纯本地。
- 任务状态登记：测试全过记 `gate_result=PASS, task_status=TESTED`，复核+授权前不记 ACCEPTED。

## Review Focus

- bool 被当作 int 通过 span/quantity 检查（Python `isinstance(True, int)` 为真）→ Task 2 钉住 bool 先行拒绝测试。
- Unicode 数字（如全角数字）被 `\d` 放行 → Task 2 用 `[0-9]` ASCII 正则并测全角数字被拒。
- basis 嵌套对象内 null 无原因、RANGE 缺上下界只查顶层 → Task 3 钉住 basis 子字段与 RANGE 结构测试。
- evidence_ids 与 evidence_links 不一致（索引与链接漂移）→ Task 3 钉住一致性错误码测试。
- schema 与校验器条件规则漂移（只测 required 不够）→ Task 4 一致性测试覆盖六项：required、类型与可空性、闭枚举、Decimal 词法、数值范围与数组约束、条件必填。

---

### Task 1: Schema 文件与命名空间脚手架

**Files:**
- Create: `e02/contracts/fact_schema.json`
- Create: `e02/tests/test_schema_file.py`
- Create: `e02/README.md`

**Interfaces:**
- Consumes: spec §2 六对象字段表、§4 共享规则 8/9/10。
- Produces: `$defs` 键名（后续任务与一致性测试依赖）：`source_record`、`product`、`subject`、`ontology`、`evidence`、`candidate_fact`、`common_metadata`、`decimal_string`、`basis`、`evidence_link`。

- [ ] **Step 1: Write the failing test**

```python
import json, os, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..", "contracts", "fact_schema.json")

class TestSchemaFile(unittest.TestCase):
    def setUp(self):
        self.schema = json.load(open(ROOT, encoding="utf-8"))

    def test_six_objects_and_common(self):
        defs = self.schema["$defs"]
        for name in ["source_record", "product", "subject", "ontology",
                     "evidence", "candidate_fact", "common_metadata"]:
            self.assertIn(name, defs)

    def test_each_object_requires_schema_version(self):
        for name, spec in self.schema["$defs"].items():
            if name in ("decimal_string", "basis", "evidence_link"):
                continue
            self.assertIn("schema_version", spec.get("required", []), name)

    def test_status_enum_is_three_state(self):
        en = self.schema["$defs"]["candidate_fact"]["properties"]["status"]["enum"]
        self.assertEqual(en, ["ASSERTED", "PARTIAL", "UNKNOWN"])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_schema_file -v`
Expected: FAIL（FileNotFoundError: fact_schema.json）

- [ ] **Step 3: Write minimal implementation**

创建 `e02/contracts/fact_schema.json`：顶层 `$schema: https://json-schema.org/draft/2020-12/schema`、`$id: e02-fact-schema-0.1`、`type: object`；`$defs` 含：`decimal_string`（type string + pattern）；`common_metadata`（schema_version const `e02-draft-0.1`、created_version、recorded_time、source_ref）；六对象各自 `type: object`、`additionalProperties: false`、`required` 按 spec §2.1 字段表全量列出并 `allOf: [$ref: #/$defs/common_metadata]` 或内联公共字段；`candidate_fact.status` enum 三态；`subject_kind` enum 四值；`qualifier` 至少含 EXACT/APPROXIMATE/RANGE/LESS_THAN；`evidence_links` 数组项 `$ref: evidence_link`（evidence_id + relation 三枚举）。

同步写 `e02/README.md`：命名空间纪律（E01/封包只读）、运行命令、版本纪律三行要点。

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_schema_file -v`
Expected: PASS（3 tests）

- [ ] **Step 5: Commit**（本地无 git 仓库时跳过提交，改在 Task 4 收尾登记 hash）

### Task 2: 校验器核心（结构/Decimal/枚举/span）

**Files:**
- Create: `e02/src/contract_validator.py`
- Create: `e02/tests/test_validator_core.py`

**Interfaces:**
- Consumes: Task 1 的 `$defs` 键名与 required 清单。
- Produces: `validate_record(record, kind) -> list[str]`；`REQUIRED: dict[str, list[str]]`（Task 4 一致性测试依赖）；`SCHEMA_VERSION = "e02-draft-0.1"`。

- [ ] **Step 1: Write the failing test**

```python
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from contract_validator import validate_record

def evidence(**kw):
    base = {"schema_version": "e02-draft-0.1", "evidence_id": "EV1",
            "source_id": "S1", "source_sha256": "a" * 64, "start": 0,
            "end": 5, "quote": "hello", "context_refs": [],
            "discovery_method": "rule", "source_group": "G1",
            "created_version": "e02-draft-0.1", "recorded_time": "2026-12-12T00:00:00Z",
            "source_ref": "synthetic"}
    base.update(kw)
    return base

class TestValidatorCore(unittest.TestCase):
    def test_valid_evidence_passes(self):
        self.assertEqual(validate_record(evidence(), "evidence"), [])

    def test_bool_span_rejected(self):
        self.assertIn("E_SPAN", validate_record(evidence(start=True), "evidence"))

    def test_quote_len_mismatch(self):
        self.assertIn("E_QUOTE_LEN", validate_record(evidence(quote="hi"), "evidence"))

    def test_bad_sha_format(self):
        self.assertIn("E_SHA_FORMAT", validate_record(evidence(source_sha256="XYZ"), "evidence"))

    def test_wrong_schema_version(self):
        self.assertIn("E_SCHEMA_VERSION", validate_record(evidence(schema_version="0.9"), "evidence"))

    def test_missing_field(self):
        rec = evidence(); del rec["quote"]
        self.assertIn("E_MISSING_FIELD", validate_record(rec, "evidence"))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_validator_core -v`
Expected: FAIL（ModuleNotFoundError: contract_validator）

- [ ] **Step 3: Write minimal implementation**

```python
"""E02-F T04 record-level contract validator (DEV draft e02-draft-0.1)."""
import re
from decimal import Decimal, InvalidOperation

SCHEMA_VERSION = "e02-draft-0.1"
DECIMAL_RE = re.compile(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?\Z")
SHA_RE = re.compile(r"[0-9a-f]{64}\Z")

REQUIRED = {
    "source_record": ["source_id", "product_id", "source_field", "raw_text", "sha256",
                      "snapshot_id", "language", "origin_group"],
    "product": ["product_id", "family_id", "product_type", "type_policy_version",
                "variants", "source_ids"],
    "subject": ["subject_id", "product_id", "subject_kind", "quantity",
                "count_unit", "identity_evidence_ids"],
    "ontology": ["attribute_id", "version", "definition", "value_type", "dimension",
                 "allowed_units", "canonical_unit", "basis_policy", "state_policy",
                 "subject_policy", "applicability", "relations", "evidence_policy",
                 "risk_policy", "status", "provenance", "approval_ref"],
    "evidence": ["evidence_id", "source_id", "source_sha256", "start", "end",
                 "quote", "context_refs", "discovery_method", "source_group"],
    "candidate_fact": ["fact_id", "product_id", "subject_id", "subject_kind",
                       "attribute_id", "attribute_version", "raw_value",
                       "normalized_value", "unit", "basis", "product_state",
                       "qualifier", "assertion_kind", "evidence_ids",
                       "derivation_ref", "source_assertor", "valid_time",
                       "status", "unknown_reasons", "evidence_links"],
}
COMMON_REQUIRED = ["schema_version", "created_version", "recorded_time", "source_ref"]
ENUMS = {
    "subject_kind": {"PRODUCT", "VARIANT", "PACKAGE", "INGREDIENT"},
}

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)

def check_decimal(value):
    if isinstance(value, bool) or not isinstance(value, str):
        return "E_DECIMAL"
    if not DECIMAL_RE.match(value):
        return "E_DECIMAL"
    try:
        d = Decimal(value)
    except InvalidOperation:
        return "E_DECIMAL"
    return None if d.is_finite() else "E_DECIMAL"

def validate_record(record, kind):
    if kind not in REQUIRED:
        return ["E_KIND"]
    errors = []
    if record.get("schema_version") != SCHEMA_VERSION:
        errors.append("E_SCHEMA_VERSION")
    for field in COMMON_REQUIRED + REQUIRED[kind]:
        if field not in record:
            errors.append("E_MISSING_FIELD")
    if kind == "evidence":
        start, end, quote = record.get("start"), record.get("end"), record.get("quote")
        span_ok = _is_int(start) and _is_int(end) and start >= 0 and (end - start) > 0
        if not span_ok:
            errors.append("E_SPAN")
        elif isinstance(quote, str) and len(quote) != end - start:
            errors.append("E_QUOTE_LEN")
        sha = record.get("source_sha256")
        if not (isinstance(sha, str) and SHA_RE.match(sha)):
            errors.append("E_SHA_FORMAT")
    return errors
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_validator_core -v`
Expected: PASS（6 tests）

> 实施时以 Step 3 的完整函数为准（Task 2 只实现 evidence 分支核心，其余 kinds 分支由 Task 3 补条件规则）。

### Task 3: 条件矩阵、关系与证据链接

**Files:**
- Modify: `e02/src/contract_validator.py`
- Create: `e02/tests/test_validator_conditional.py`

**Interfaces:**
- Consumes: Task 2 的 `validate_record`、`REQUIRED`、`check_decimal`。
- Produces: candidate_fact 条件规则（status 三态 × assertion_kind、evidence_ids/unknown_reasons/derivation_ref 矩阵、RANGE/LESS_THAN 结构、evidence_links 一致性）；错误码 `E_CONDITIONAL`、`E_NULL_WITHOUT_REASON` 扩展。

- [ ] **Step 1: Write the failing test**

```python
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from contract_validator import validate_record

def fact(**kw):
    base = {"schema_version": "e02-draft-0.1", "created_version": "e02-draft-0.1",
            "recorded_time": "2026-12-12T00:00:00Z", "source_ref": "synthetic",
            "fact_id": "F1", "product_id": "P1", "subject_id": "S1",
            "subject_kind": "PRODUCT", "attribute_id": "food.net_mass",
            "attribute_version": "v2", "raw_value": "500g", "normalized_value": "500",
            "unit": "g", "basis": {"kind": "PER_PACKAGE", "quantity": "1", "unit": "package"},
            "product_state": "UNKNOWN", "qualifier": "EXACT",
            "assertion_kind": "SOURCE", "evidence_ids": ["EV1"],
            "derivation_ref": None, "source_assertor": "rule",
            "valid_time": None, "status": "ASSERTED", "unknown_reasons": [],
            "evidence_links": [{"evidence_id": "EV1", "relation": "SUPPORTS"}]}
    base.update(kw)
    return base

class TestConditional(unittest.TestCase):
    def test_tc01_publish_status_rejected(self):
        self.assertIn("E_ENUM", validate_record(fact(status="PUBLISH"), "candidate_fact"))

    def test_tc02_partial_with_reason_passes(self):
        rec = fact(status="PARTIAL", unknown_reasons=["BASIS_MISSING"])
        self.assertEqual(validate_record(rec, "candidate_fact"), [])

    def test_tc03_unknown_without_reason_rejected(self):
        rec = fact(status="UNKNOWN", normalized_value=None, evidence_ids=[], unknown_reasons=[])
        self.assertIn("E_NULL_WITHOUT_REASON", validate_record(rec, "candidate_fact"))

    def test_tc05_computed_without_derivation_rejected(self):
        self.assertIn("E_CONDITIONAL", validate_record(fact(assertion_kind="COMPUTED"), "candidate_fact"))

    def test_tc06_range_without_bounds_rejected(self):
        self.assertIn("E_CONDITIONAL", validate_record(fact(qualifier="RANGE"), "candidate_fact"))

    def test_links_mismatch_rejected(self):
        rec = fact(evidence_links=[{"evidence_id": "EV9", "relation": "SUPPORTS"}])
        self.assertIn("E_EVIDENCE_IDS", validate_record(rec, "candidate_fact"))

    def test_unicode_digit_decimal_rejected(self):
        self.assertIn("E_DECIMAL", validate_record(fact(normalized_value="５００"), "candidate_fact"))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_validator_conditional -v`
Expected: FAIL（条件规则未实现）

- [ ] **Step 3: Write minimal implementation**

在 `validate_record` 的 candidate_fact 分支追加：status 枚举（ASSERTED/PARTIAL/UNKNOWN → `E_ENUM`）；normalized_value 非 null 时 `check_decimal`；条件矩阵：status=ASSERTED 或 assertion_kind=COMPUTED 时 evidence_ids 非空（`E_EVIDENCE_IDS`）；status=PARTIAL 时 unknown_reasons 非空（`E_NULL_WITHOUT_REASON`）；status=UNKNOWN 时 unknown_reasons 非空；assertion_kind=COMPUTED 时 derivation_ref 非空（`E_CONDITIONAL`）；qualifier=RANGE 时 basis 须含 lower/upper 十进制字段、LESS_THAN 时须含 threshold 字段（`E_CONDITIONAL`）；evidence_links 中每个 relation ∈ {SUPPORTS, CONTRADICTS, INSUFFICIENT} 且 evidence_link 的 evidence_id 集合须与 evidence_ids 集合一致（`E_EVIDENCE_IDS`）；subject 的 parent_id 允许 null（规则层面不强制，TC04-04 由 subject 正控覆盖）；包装数量已知时正整数校验（subject.quantity 为 int 且 >0 或 null+原因，归 E_CONDITIONAL）。

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_validator_conditional -v`
Expected: PASS（7 tests，含 TC04-01/02/03/05/06）

### Task 4: 一致性测试、批量接口与收尾登记

**Files:**
- Modify: `e02/src/contract_validator.py`（追加 `validate_batch`）
- Create: `e02/tests/test_consistency.py`

**Interfaces:**
- Consumes: Task 1 schema 的 required/enum/type；Task 2–3 的 `REQUIRED`/`ENUMS`。
- Produces: `validate_batch(records, kind) -> {"errors": [...], "not_checked": [...]}`。

- [ ] **Step 1: Write the failing test**

```python
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import contract_validator as cv

ROOT = os.path.join(os.path.dirname(__file__), "..", "contracts", "fact_schema.json")

class TestConsistency(unittest.TestCase):
    def setUp(self):
        self.schema = json.load(open(ROOT, encoding="utf-8"))

    def test_required_lists_match(self):
        # schema required 去除 common 四项后须与校验器 REQUIRED 逐项相等
        for kind, spec in self.schema["$defs"].items():
            if kind not in cv.REQUIRED:
                continue
            schema_req = [f for f in spec.get("required", []) if f not in cv.COMMON_REQUIRED]
            self.assertEqual(sorted(schema_req), sorted(cv.REQUIRED[kind]), kind)

    def test_tc08_batch_reports_not_checked(self):
        out = cv.validate_batch([], "evidence")
        self.assertIn("reference_existence", out["not_checked"])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e02.tests.test_consistency -v`
Expected: FAIL（validate_batch 未定义）

- [ ] **Step 3: Write minimal implementation**

追加 `validate_batch`：逐条 `validate_record` 汇总错误码计数与首批样本；返回 `{"errors": [...], "not_checked": ["reference_existence"]}`（TC04-08）。一致性测试同时比对：闭枚举集合（status/subject_kind/qualifier/assertion_kind/relation）、Decimal 正则模式字符串、数组类型字段清单——任一漂移即测试失败（TC04-07）。

- [ ] **Step 4: Full verification**

Run: `cd /d/projects && python3 -m unittest discover -s e02/tests -v` → PASS；T01 对账脚本复验 E01 SHA 30/30；登记 `gate_result=PASS, task_status=TESTED`（不记 ACCEPTED）。

- [ ] **Step 5: Commit**（无 git 时登记文件 hash 清单代替）

## Self-Review

- Spec coverage：§2 六对象→Task 1；§4 规则 1–7→Task 2–3；§4.8 公共元数据→Task 1 COMMON + Task 2 检查；§4.9 关系→Task 3 evidence_links 与本体关系枚举条目；§4.10 Decimal→Task 2 正则与 Unicode 数字测试；§5 接口/错误码→Task 2–4；§6 负控→Task 2–4 测试；§7 验收 1–5→Task 4 Step 4。
- Placeholder scan：无未完成标记；validate_batch 钩子行为已写死（返回 NOT_CHECKED）。
- Type consistency：`validate_record(record, kind) -> list[str]`、`validate_batch(records, kind) -> dict`、`REQUIRED`/`COMMON_REQUIRED`/`SCHEMA_VERSION` 命名全程一致。
- Review Focus 覆盖：bool-as-int→Task 2；Unicode 数字→Task 3；basis 嵌套/RANGE→Task 3；links 一致性→Task 3；六项一致性→Task 4。