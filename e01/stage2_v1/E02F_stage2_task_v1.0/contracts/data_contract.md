# 核心数据与接口契约（草案，DEV验证后冻结）

统一 JSONL UTF-8，原始文件字节hash及字段文本UTF-8 hash分别保存；字符位置为Unicode code point [start,end)，不先改写空白；数值使用十进制字符串（禁止NaN、Infinity、bool），规范单位和转换公式登记；缺失null+reason，不使用空串/0冒充。所有记录有schema_version、稳定ID、创建版本、时间、来源；原始快照不可变。

| 对象/文件 | 必须字段及约束 |
|---|---|
| source_records.jsonl | source_id, product_id, source_field, raw_text, sha256, snapshot_id, source_uri/locator, language, origin_group；来源同源组不等于独立证据 |
| products.jsonl | product_id, family_id, product_type, type_policy_version, variants, source_ids；分类未知单列 |
| subjects.jsonl | subject_id, product_id, subject_kind(PRODUCT/VARIANT/PACKAGE/INGREDIENT), parent_id, quantity, count_unit, identity_evidence_ids；包装图无环、数量正整数且明确组成，未知不猜 |
| ontology.jsonl | attribute_id, version, definition, value_type, dimension, allowed_units, canonical_unit, basis_policy, state_policy, subject_policy, applicability, relations, evidence_policy, risk_policy, status, provenance, approval_ref；父属性net_content不独立计分 |
| evidence.jsonl | evidence_id, source_id, source_sha256, start,end, quote, context_refs, discovery_method, source_group；原文回验与语义支持独立 |
| candidate_facts.jsonl | fact_id, product_id, subject_id, subject_kind, attribute_id, attribute_version, raw_value, normalized_value, unit, basis(kind,quantity,unit), product_state, qualifier(EXACT/APPROXIMATE/RANGE/LESS_THAN等), assertion_kind, evidence_ids, derivation_ref, source_assertor, valid_time, recorded_time, status, unknown_reasons；完整值声明、部分断言、计算事实分离；未知主体/基准不能伪装完整 |
| reference_facts.jsonl | 与事实共同结构，另有ref_id, ref_status, publishable, approved_evidence_alternatives, risk_tags, reviewer_decision_ids；仅评分环境可读 |
| reference_coverage.jsonl | product_id, attribute_id, subject/context, state, ref_ids, reason, reviewer_ids；明确适用及未观察/冲突，不将其作不存在真值 |
| candidate_decisions.jsonl | arm, run_id, fact_id, candidate_hash, decision(PUBLISH/BLOCK/REVIEW), reason_codes, rule_version, source_snapshot, ontology_version；D不得改写候选 |
| risk_adjudication.jsonl | blinded_output_id, risk_class, unsafe, reason, reviewer_id, disagreement/adjudication_id；独立于门禁判定 |
| change_proposals.jsonl | proposal_id, op, base_version/hash, candidate_definition, evidence_ids, business_use, affected_types, reason, status, approvals；并发CAS与授权分离 |
| impact_records.jsonl | proposal_id, object_id, dependency_version, reason, action(INHERIT/RECHECK/RECOMPUTE/BLOCK), before_hash, after_hash, approval_ref |
| cost_ledger.jsonl | run_id, arm, product/family_id, activity, actor_role, start/end, active_seconds, wall_seconds, tokens_in/out, retry, model_id, compute_cost, currency, rate_basis, cost_class(SETUP/MARGINAL/MAINTENANCE/RESEARCH), notes |

关系必须版本化：EQUIVALENT/IS_A/COMPONENT_OF/DECLARATION_OF/DERIVABLE_FROM/SUPERSEDES。语义关联不自动构成转换公式。证据关系 SUPPORTS/CONTRADICTS/INSUFFICIENT，支持某条来源声明不代表现实事实真实性。原文回验仅检查完整性；语义和数值绑定应独立验证。E0关键词候选、E1存在、E2完整命题证据；现实核验另设维度，不把E2当独立检测。

## 运行接口（目标，不是现有API）
- ingest(snapshot) -> sources, products, subjects, audit
- discover_attributes(sources, ontology_version) -> concepts/evidence/proposals
- extract_facts(arm, sources, ontology_view, run_config) -> immutable candidates + logs
- verify_evidence(candidate, sources) -> binding + semantic_policy_result
- validate_fact(candidate, ontology, subject_graph, rule_version) -> decision + reasons
- score(sealed_predictions, independent_ref, evaluation_config) -> counts/metrics/diagnostics
- impact(change, dependency_graph, inventory) -> impact records; publish(change, authorization, base_hash) -> new immutable manifest or blocked
- query_product_knowledge(version, product, use_case) -> authorized facts with provenance

所有接口记录输入版本、输出hash、错误码。发布授权与评估评分环境隔离；生产gate不读取REF-F。任一不确定前提用BLOCK/REVIEW，保留候选及原文。不得从无糖/无咖啡因/无反式脂肪直接生成零定量；不将Sodium Caseinate当钠含量、配料油当商品油、冲泡水当净体积、历史起源当原产国。计量转换维度一致、精度规则明确；近似两列不可反推精确份量；不同来源、主体或基准不自动判冲突。
