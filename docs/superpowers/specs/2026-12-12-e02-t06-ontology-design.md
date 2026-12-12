# E02-F T06 规范本体与兼容层设计（DEV 草案）

- 日期：2026-12-12
- 任务：E02-F WP1 / T06（依赖 T01 ✓、T04 ✓；REF-N 专家复核 PENDING，按任务包无批准时用独立草案和合成隔离）
- 上游：GPT Stage2 任务包 T06、`contracts/data_contract.md` ontology 节、E01 REF-N v2（42 条，freeze expert_review=PENDING）
- 状态：设计稿，待 GPT 审核（关键节点）后进入 writing-plans

## 1. 定位

T06 是规范本体兼容层：把 E01 REF-N v2（42 条规范定义）适配为 T04 `ontology` 契约记录，绑定版本与文件哈希；因专家复核未完成，适配层以 **DRAFT_UNAPPROVED** 状态运行——DEV/合成开发可用，正式评价被门禁阻断（`formal_evaluation_allowed=False`），直至具名专家结论 + 签核到位后翻转为 APPROVED。单位换算只做同维度确定性换算；父属性不重复计分在本层给出可计分集合。

## 2. 适配映射（REF-N v2 → T04 ontology）

| T04 字段 | 来源/派生规则 | 状态 |
|---|---|---|
| attribute_id | REF-N attribute_id 直映 | 定版 |
| version | REF-N reference_version 直映 | 定版 |
| definition | REF-N definition 直映 | 定版 |
| value_type | REF-N data_type 直映 | 定版 |
| canonical_unit | REF-N unit（空→null） | 定版 |
| measurement_basis → basis_policy.basis | REF-N measurement_basis（空→"unspecified"） | 草案 |
| applicability | REF-N applicable_product_types 直映 | 定版 |
| provenance | REF-N reference_source 直映 | 定版 |
| dimension | 由 canonical_unit 派生（C013-03）：mass=[mg,g,kg]、volume=[mL,L]、energy=[kJ,kcal]、count=[items]、ratio=[%]；unit 为空→NONE（无量纲）；unit 非空但不在受控表→UNKNOWN（阻断转换） | 草案 |
| allowed_units | 由 dimension 派生闭集：NONE=[]、UNKNOWN=[]（且转换拒绝）；ratio 的 % 须显式绑定分母口径后才可用 | 草案 |
| state_policy | 草案默认 {"unknown": "null+reason", "missing": "null+reason"} | 草案 |
| subject_policy | 草案默认 {"default_subject_kind": "PRODUCT"}；net_mass/volume/net_count 限定 PACKAGE-or-PRODUCT 的细化留专家 | 草案 |
| evidence_policy | 草案默认 {"min_evidence_for_asserted": 1} | 草案 |
| risk_policy | 草案期恒 {"status": "UNASSESSED"}；requirement_level 单独保留字段不得直映风险等级（C013-04） | 草案 |
| relations | 父子映射（见 §3）：子属性含 IS_A 条目指向父属性（含目标版本）；not_equivalent_to 转为 bundle 级 `semantic_constraints` 机器可读清单（{kind: NOT_EQUIVALENT, source/target 属性+版本}），纳入 bundle 哈希覆盖，不得有损丢弃（C013-02） | 草案 |
| status | freeze expert_review=COMPLETE → APPROVED，否则 DRAFT_UNAPPROVED | 绑定 |
| approval_ref | APPROVED 时填 freeze sha256 前缀引用，草案期为 null | 绑定 |

公共元数据（schema_version 等）按 T04 common 规则填（created_version=ontology 版本串，recorded_time 用确定性导入时间常量，与 T05 IMPORT_RECORDED_TIME 同口径）。

## 3. 父子关系与不重复计分

父子映射沿用 E01 评估口径：`food.net_content` 为父，子为 `food.net_mass`/`food.volume`/`food.net_count`；`food.flavor` 为父，子为 `food.milk_flavor`。

计分政策机器可读（C013-01）：`food.net_content` 为 STRUCTURAL_ONLY（恒不独立计分：仅父存在时计分集为空，父+子时仅子计分；不删除原始证据/候选记录）；`food.flavor` 为 CONTEXTUAL_PARENT（跨主体事实级去重归 T11，T06 只提供政策）。`scored_attribute_ids(fact_attribute_ids)` 仅执行结构性父排除，作为有限用途辅助接口，**不能**作为完整事实评价器（C013-06：事实级重复判断需主体/变体/值/计量上下文，由 T11 承担）。关系方向：子记录 relations 含 IS_A 条目指向父属性，target_version 为父条目版本；另须核对 E01 既有 milk_ingredient→key_ingredient 关系是否遗漏（以实际 REF-N 与配套关系产物为准，不得凭示例新增）。

## 4. 单位换算

`convert(value_decimal_str, from_unit, to_unit, dimension)`（C013-03）：同单位直通也必须先验证单位在受控表中、维度与属性维度一致、数值合法（Decimal 且有限）；UNKNOWN 单位（5xyz→xyz）、错维度（5g→g 标 VOLUME）、COUNT 非正整数（2.5items）、NaN 一律拒绝。因子：mass 以 g 为基准（mg=0.001，kg=1000），volume 以 mL 为基准（L=1000），energy 以 kJ 为基准（1 kcal = 4.184 kJ，精确因子）；非终止结果按冻结精度政策量化（6 位小数，ROUND_HALF_EVEN）并输出规范化 Decimal 字符串（去尾零）。COUNT 只接受正整数。不做 net_mass↔volume 跨维度换算。转换表版本（CONVERSION_TABLE_VERSION=v1）纳入 bundle 哈希；转换表或语义约束变更使既有批准自动失效（TC06-13）。

## 5. 版本绑定与门禁

`load_ontology(refn_path, freeze_path)`：

1. 计算 refn 文件 sha256，与 freeze.sha256 比对，不一致抛 ValueError（拒绝加载）。
2. 条目数与 freeze.entries 比对（不硬编码 42），不一致抛 ValueError；重复 attribute_id 在建索引前拒绝。
3. 关系完整性：IS_A 目标 ID 与版本必须存在，禁止自环与层级循环（TC06-06）。
4. 三层批准状态（C013-05），互不替代：`source_approval_status`（freeze expert_review=COMPLETE 时 APPROVED，否则 PENDING）、`adapter_approval_status`（派生政策经具名专家确认且适配产物哈希绑定时 APPROVED，否则 DRAFT_UNAPPROVED）、`ontology_approval_gate`（HOLD 直至前两层皆 APPROVED）、`formal_evaluation_allowed` 恒 False（须另行实验授权签核，T06 不自行置 True）。`approval_ref` 只用完整 SHA256（禁前缀冒充），绑定实际适配输出；任一绑定内容变化旧审批自动失效；禁止刷新预期哈希或改状态字段自动批准（TC06-11/12/13/14）。
5. 每条属性记录过 T04 `validate_record(kind="ontology")`，错误聚合报告（适配产物必须全过自身契约）。
6. 确定性元数据：recorded_time 固定常量仅为批次标记，不冒充实际导入时间（真实运行时间只进运行日志）；派生产物标记独立 DEV 草案，不写回 E01、不进入正式评价环境（C013-07）。

## 6. 交付物

| 路径 | 内容 |
|---|---|
| `e02/src/ontology.py` | `load_ontology`、`convert`、`is_applicable`、`scored_attribute_ids`、`parent_of`/`children_of` |
| `e02/tests/test_ontology.py` | 绑定、草案门禁、换算、适用性、父子抑制、适配全过 T04 校验 |
| `e02/reports/ontology_adapter_report.json` | 首次适配报告：42 条映射、派生字段清单、有损项登记、bundle 状态 |

## 7. 验收（T06 gate）

1. 篡改 REF-N 文件一字 → sha 不一致拒绝加载。
2. 草案期 formal_evaluation_allowed=False 且 bundle status=DRAFT_UNAPPROVED；42 条适配记录全过 T04 validate_record。
3. 换算：500g→0.5kg、250mL→0.25L 精确；跨维度/未知单位返回 None+原因。
4. 父抑制（C013-01）：{net_content} → 计分集为空（TC06-01）；{net_content, net_mass} → 只含 net_mass；仅 {flavor} → 保留（TC06-02）；不同变体分别有父/子属性不跨主体抑制（TC06-03，scored 接口仅结构性排除）。
5. 适用性：food.volume 对 dairy 为 True；虚构 product_type 为 False（闭集外不默填）。
6. E01 冻结字节未改动（SHA256SUMS 复验）。
7. 负控 TC06-04~14：not_equivalent 机器可读保留、重复 ID 拒绝、关系目标/版本/循环拒绝、未知单位同单位拒绝、错维度拒绝、能量换算与非终止小数按冻结精度、risk 直映拒绝（UNASSESSED）、COMPLETE 无有效批准维持 HOLD、来源获批但派生未批维持 DRAFT、批准后改单位表/约束旧审批失效、本体获批但实验门禁未过正式评价续 HOLD。

## 8. 开放问题（GPT 评审）

- Q1：APPROVE_WITH_CHANGES — 受控单位表可接受，须区分 NONE/UNKNOWN 并补齐 energy/count 政策（C013-03，§2/§4 已修订）。
- Q2：APPROVE_WITH_CHANGES — IS_A 可接受；not_equivalent_to 必须机器可读保留（C013-02，bundle semantic_constraints）。
- Q3：REJECT — net_content 结构性父属性恒不独立计分（C013-01，§3 已修订）；普通父属性去重归 T11（C013-06）。
- Q4：APPROVE_WITH_CHANGES — 草案策略须显式标记未批准语义，risk 不得直映（C013-04）。
- Q5：APPROVE_WITH_CHANGES — 三层批准分离（C013-05，§5 已修订）。
- 附带 C013-06（父子抑制事实上下文归 T11）、C013-07（完整性与确定性元数据）入册；负控 TC06-01~14。spec 直接冻结 HOLD，修订入册后进入 writing-plans。

## 自检记录

- 占位扫描：无 TBD；未决项显式列 Q1–Q5。
- 一致性：与 registry T06（依赖 T01/T04、主交付 src/ontology.py、验收版本绑定+父属性不重复计分）一致；与 T04 ontology schema 字段一致。
- 范围：单模块 ontology.py + 一份适配报告，可由一份实施计划覆盖。
- 歧义：派生表与策略默认值均显式写死（§2–§4）；父单独计分与 relations 方向两处歧义已由 GPT-013 裁决并入册（§8）。
