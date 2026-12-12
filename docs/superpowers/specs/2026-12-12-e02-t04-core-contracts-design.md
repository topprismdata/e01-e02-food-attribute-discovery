# E02-F T04 统一事实/证据/本体契约设计（DEV 草案）

- 日期：2026-12-12
- 任务：E02-F WP1 / T04（依赖 T03 ✓；T02 本地默认已确认）
- 上游契约源：GPT Stage2 任务包 `contracts/data_contract.md`（草案，DEV 验证后冻结）、`docs/03_acceptance.md` 门禁与 KT 负控清单
- 状态：GPT-011 APPROVE_WITH_CHANGES（writing-plans GO；spec 直接冻结 HOLD，修订入册后生效）

## 1. 背景与定位

T04 是第二阶段地基：统一事实、证据、本体三组核心对象的机器可校验契约（schema_version=`e02-draft-0.1`，DEV 后冻结）。T05 快照/主体图、T06 本体兼容层、T07–T09 实验执行器、T10–T12 治理评价全部依赖本契约。契约不合格的后果按 `03_acceptance.md` 状态机登记 FAIL/HOLD，不以占位 PASS 放行。

命名空间：`D:/projects/e02/`（新建；E01 冻结字节与 GPT 封包 `e01/stage2_v1/E02F_stage2_task_v1.0/` 只读不写）。

## 2. 范围

### 2.1 纳入（6 对象）

| 对象 | 文件键 | 核心字段（源自 data_contract.md） |
|---|---|---|
| 来源记录 | source_records | source_id, product_id, source_field, raw_text, sha256, snapshot_id, source_uri/locator, language, origin_group |
| 商品 | products | product_id, family_id, product_type, type_policy_version, variants, source_ids |
| 主体 | subjects | subject_id, product_id, subject_kind(PRODUCT/VARIANT/PACKAGE/INGREDIENT), parent_id, quantity, count_unit, identity_evidence_ids |
| 本体属性 | ontology | attribute_id, version, definition, value_type, dimension, allowed_units, canonical_unit, basis_policy, state_policy, subject_policy, applicability, relations, evidence_policy, risk_policy, status, provenance, approval_ref |
| 证据 | evidence | evidence_id, source_id, source_sha256, start, end, quote, context_refs, discovery_method, source_group |
| 候选事实 | candidate_facts | fact_id, product_id, subject_id, subject_kind, attribute_id, attribute_version, raw_value, normalized_value, unit, basis{kind,quantity,unit}, product_state, qualifier(EXACT/APPROXIMATE/RANGE/LESS_THAN…), assertion_kind, evidence_ids, derivation_ref, source_assertor, valid_time, recorded_time, status(ASSERTED/PARTIAL/UNKNOWN), unknown_reasons, evidence_links |

### 2.2 明确排除（后续任务）

reference_facts、reference_coverage（T11/T16）、candidate_decisions、risk_adjudication（T10/T11）、change_proposals、impact_records（T20/T21）、cost_ledger（T09/T19）不在 T04 定义内，但共享规则（Decimal、null+reason、版本字段）须可复用于这些对象。

### 2.3 图级校验归属

主体图无环、parent 存在性、数量组成展开属 T05（ingest 时对集合校验）；T04 校验器只做单记录语义校验 + 可选的集合内引用存在性检查接口（实现可留空操作钩子，T05 接入）。

## 3. 交付物

| 路径 | 内容 |
|---|---|
| `e02/contracts/fact_schema.json` | JSON Schema draft 2020-12；`$defs` 六对象 + 共享 `$defs`（decimal_string、basis、qualifier、span） |
| `e02/src/contract_validator.py` | 纯 Python 语义校验器（零新依赖）：`validate_record(obj, kind)`、`validate_batch(records, kind)` 返回错误码列表 |
| `e02/tests/test_contracts.py` | 正控（合法记录通过）+ 负控（KT10/KT13 子集及缺字段/未知值） |
| `e02/README.md` | 命名空间说明、运行方式、版本纪律 |

## 4. 共享规则（硬约束）

1. **数值**：定量值一律十进制字符串（正则 `-?(0|[1-9][0-9]*)(\.[0-9]+)?`，ASCII 数字），解析用 `decimal.Decimal` 且必须 finite；拒绝 NaN、Infinity、bool、JSON number、空串。
2. **缺失**：未知用 `null` 且必须带非空 `unknown_reasons`（候选事实）/ reason 字段；禁止以 `""`、`0`、`false` 冒充缺失。
3. **枚举**：subject_kind、qualifier、assertion_kind、basis.kind 为闭枚举，未知值拒绝（不得默填默认）。`candidate_facts.status` 仅允许 ASSERTED/PARTIAL/UNKNOWN（完整/部分/纯未知三态）；PUBLISH/BLOCK/REVIEW 为 T10 `candidate_decisions.decision`，禁止出现在 candidate_facts（TC04-01）。assertion_kind 区分来源断言（SOURCE）与计算事实（COMPUTED），计算事实 derivation_ref 必填（TC04-05）。
4. **原文定位**：span 为 Unicode code point `[start, end)`（Python str 索引即码点），start
 小于 end，均为非 bool 的 int；quote 的码点长度必须等于 end-start；source_sha256 为 64 位小写 hex（记录级仅查格式，原文回验属 T10）。
5. **证据与条件矩阵**（C011-02）：完整来源断言 evidence_ids 非空、derivation_ref 可空；部分来源断言（PARTIAL）evidence_ids 非空、`unknown_reasons` 必填、derivation_ref 可空；纯未知记录（UNKNOWN）evidence_ids 可空、`unknown_reasons` 必填；完整计算事实（COMPUTED+ASSERTED）evidence_ids 非空（可引用继承证据）、derivation_ref 必填。`normalized_value=null` 不必然无证据（可能属性存在但不可完整解析）；null 规则只针对语义必要字段——根主体 `parent_id=null`、非计算事实 `derivation_ref=null` 为合法结构（TC04-04）。RANGE 必须含上下界结构、LESS_THAN 必须含比较阈值（TC04-06），不得只有枚举名。TC04-02：PARTIAL 有证据缺基准但原因明确 → 结构校验通过；TC04-03：UNKNOWN 无证据无原因 → 拒绝。
6. **版本**：每条记录必填 `schema_version`（常量 `e02-draft-0.1`）；ontology.version 与 fact.attribute_version 独立版本化；校验器不修改输入记录。
7. **不默填**：校验器只返回错误码，不写默认值、不补字段、不改写记录。
8. **公共元数据**（C011-03）：共享 `$defs` 定义 `schema_version`、稳定 ID、`created_version`（创建版本）、`recorded_time`（记录时间，区别于业务 `valid_time`）、来源引用；原始文件字节 hash 与字段文本 UTF-8 hash 分别保存、不得混用；schema 版本与属性定义版本（ontology.version / attribute_version）独立版本化。
9. **关系结构**（C011-04）：本体关系闭枚举 EQUIVALENT/IS_A/COMPONENT_OF/DECLARATION_OF/DERIVABLE_FROM/SUPERSEDES（引用须带属性版本）；证据关系闭枚举 SUPPORTS/CONTRADICTS/INSUFFICIENT 绑定具体事实与具体证据，通过 candidate_facts 内嵌 `evidence_links[]`（{evidence_id, relation}）表达，`evidence_ids` 仅作引用索引，不新增第七类顶层对象；E0/E1/E2 判定字段预留结构，实际语义判定归 T10。
10. **Decimal 词法**：使用 ASCII 数字正则 `[0-9]`（不用 `\d`，避免 Unicode 数字）；包装数量、span 索引等结构性整数不适用定量 Decimal 字符串规则，包装数量已知时须为正整数。

## 5. 校验器接口与错误码

- `validate_record(record, kind) -> list[str]`：kind 为六对象之一；返回错误码列表（空 = 通过）。错误码：`E_KIND`、`E_SCHEMA_VERSION`、`E_MISSING_FIELD`、`E_TYPE`、`E_DECIMAL`、`E_NULL_WITHOUT_REASON`、`E_ENUM`、`E_SPAN`、`E_QUOTE_LEN`、`E_EVIDENCE_IDS`、`E_SHA_FORMAT`。
- `validate_batch(records, kind) -> dict`：汇总计数与首批错误样本；图级引用存在性钩子默认关闭，T05 接入。
- 真相源分工：`fact_schema.json` 为规范文本；校验器实现语义层规则与结构层最小交集（required/类型/枚举）。required 清单一致性由测试钉住（解析 schema 的 required 与校验器期望清单比对），避免双真相源漂移。一致性范围扩展（C011-05）：required、字段类型与可空性、闭枚举、Decimal 词法、数值范围与数组约束、条件必填规则六项均须一致，并有专门一致性测试（TC04-07：不一致 → 测试失败）。校验器不得表述为完整 JSON Schema 验证器，仅为职责范围内的结构+语义校验器。
- `validate_batch` 对未执行的集合级引用检查须显式返回 `NOT_CHECKED` 清单（TC04-08），不得以空操作冒充通过；`validate_record` 返回空仅表示其职责范围内未发现错误。

## 6. 负控测试映射

| 案例 | 预期 |
|---|---|
| 合法六对象正控各 ≥1 | 错误码为空 |
| NaN / Infinity / bool / JSON number / 空串数值 | `E_DECIMAL` 或 `E_TYPE` |
| 缺必填字段 | `E_MISSING_FIELD`，且不补默认 |
| null 值无 unknown_reasons | `E_NULL_WITHOUT_REASON` |
| 未知 subject_kind / qualifier / basis.kind | `E_ENUM` |
| span 倒置/负数/bool、quote 长度不符 | `E_SPAN` / `E_QUOTE_LEN`（KT10 子集） |
| flavor 字段为数值（KT05 子集） | `E_TYPE` |
| 已断言事实 evidence_ids 为空 | `E_EVIDENCE_IDS` |
| status=PUBLISH（TC04-01） | `E_ENUM` |
| PARTIAL 有证据缺基准有原因（TC04-02） | 通过 |
| UNKNOWN 无证据无原因（TC04-03） | `E_NULL_WITHOUT_REASON` |
| 根主体 parent_id=null（TC04-04） | 通过 |
| 计算事实缺 derivation_ref（TC04-05） | `E_MISSING_FIELD` |
| RANGE 缺上下界（TC04-06） | `E_MISSING_FIELD` |
| Schema 与校验器条件约束不一致（TC04-07） | 一致性测试失败 |
| 集合引用校验未接入（TC04-08） | 返回 `NOT_CHECKED` |

KT 分工登记（C011-06）：KT05（flavor="500g" 字符串语义错误）T04 仅结构类型负控、完整语义负控归 T10；KT10/KT13 在 T04 为部分覆盖，不得登记完整 KT 通过。任务状态与测试结果分离：自动测试全过登记 `gate_result=PASS, task_status=TESTED`，复核+授权完成后才可 `ACCEPTED`。

明确不覆盖：E2 语义支持判定（T10）、主体图无环与组成展开（T05）、单位维度换算与 allowed_units 绑定校验（T06/T10）、原文 hash 回验（T10）。

## 7. 验收（T04 gate）

1. `fact_schema.json` 存在，六对象 `$defs` 可解析，required 清单与校验器一致（测试断言）。
2. 正控全过、负控全拒（错误码逐项断言）。
3. 未知不默填：缺字段输入返回错误且输入记录不被修改。
4. E01 冻结字节未改动：T01 对账脚本复验 SHA 30/30。
5. 状态机登记：PASS 仅当 1–4 全过；阻塞登记 HOLD 与对象。

## 8. 授权边界

T02 已确认本地默认：契约开发与测试只用合成/DEV 数据，真实原文不外发，校验器纯本地运行。

## 9. GPT-011 裁决结果（2026-12-12，APPROVE_WITH_CHANGES）

- Q1：status 仅 ASSERTED/PARTIAL/UNKNOWN，与发布决策（T10 PUBLISH/BLOCK/REVIEW）分离 — APPROVE_WITH_CHANGES，已落实 §4.3/§4.5。
- Q2：按事实状态与断言性质的条件矩阵执行（§4.5）— APPROVE_WITH_CHANGES。
- Q3：unit 自由字符串，allowed_units 绑定校验归 T06/T10 — APPROVE。
- Q4：`e02-draft-0.1`，DEV 后冻结，冻结须绑定 schema+校验器+版本清单哈希 — APPROVE。
- Q5：T04 预埋接口、T05 接入，未执行检查显式 NOT_CHECKED — APPROVE_WITH_CHANGES。
- 附带修订 C011-01~06 与测试 TC04-01~08 已全部入册（§4–§6）；spec 直接冻结维持 HOLD，修订入册后进入 writing-plans。

## 自检记录

- 占位扫描：无 TBD/TODO；未决项显式登记为第 9 节 Q1–Q5，不以占位冒充决定。
- 一致性：范围六对象与 registry T04 主交付（fact_schema.json）一致；Decimal/null 规则与 data_contract.md 原文一致。
- 范围：单命名空间、单 schema 文件、单校验器模块，可由一份实施计划覆盖。
- 歧义：null/原因配对、span 码点口径、错误码集合均显式写死；状态枚举与 unit 闭集两处歧义已列 Q1/Q3 待裁。