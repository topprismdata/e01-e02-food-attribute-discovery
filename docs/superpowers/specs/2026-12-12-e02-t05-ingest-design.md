# E02-F T05 输入快照及主体包装图设计（DEV 草案）

- 日期：2026-12-12
- 任务：E02-F WP1 / T05（依赖 T02 本地默认 ✓、T04 契约 TESTED ✓）
- 上游：GPT Stage2 任务包 `docs/02_work_packages.md` T05、`contracts/data_contract.md` 快照与主体节、`docs/03_acceptance.md` KT 负控
- 状态：设计稿，待 GPT 审核（关键节点）后进入 writing-plans

## 1. 定位

T05 把真实 E01 资产（AutoPKG 商品行，冻结 cohort 80）与合成 DEV 输入统一导入为**确定性不可变快照**，并建立商品/变体/包装主体图的记录层骨架与图级校验。T06 本体兼容层、T07–T09 实验执行器、T13 抽样均消费快照。快照同输入必须同哈希；父子图必须无环、无孤儿；数量必须可复算。

## 2. 范围

纳入：

1. 全字段读取（不截断；字段清单先核对源 CSV 实际列，仓库外字段须保留或显式记录排除政策，不得以三字段直接等同全部源字段）。原始文本与缺失语义分离（C012-01）：字面字符串 `null` 保留原文并按源数据政策判定、真实空串记 EMPTY_SOURCE、字段不存在/真实 null 记 MISSING_SOURCE；E01 兼容空文本仅允许出现在派生读取视图，原始来源记录及其哈希不得改变；证据跨度以指定的原始文本版本为基准。
2. 源 hash：每条 source_record 的 sha256 = raw_text 的 UTF-8 字节哈希；快照 manifest 记录逐文件/逐行清单。
3. 商品/变体/包装建模：每商品建 PRODUCT 根主体（subject_id=`{product_id}:PRODUCT`，parent_id=null）；PACKAGE/VARIANT 主体由上游解析结果以显式 subject 记录注入（T05 负责图校验与数量复算，不负责从标题猜测包装结构）。
4. 断言来源关联：subject.identity_evidence_ids 引用必须能解析到快照内 evidence 记录（存在性检查）；解析不到记孤儿错误。
5. 图级校验（补 T04 的 NOT_CHECKED reference_existence）：孤儿、环、数量复算三类负控。

排除：包装结构自动解析（T07/T08 臂职责）、REF-F 标注（T14+）、REF-N 本体绑定（T06）、语义支持判定（T10）。

### 2.6 共同图与候选图分离（C012-06）

- `base_subject_graph`：原始数据明确提供或统一预处理结果，A/B/C 共同使用。
- `candidate_subject_graph`：各实验臂自己的包装/变体解析结果，独立封存，不得回写共同输入，不得来自 C 组特有推理、正式评价参考答案或人工真值标注。
- T05 显式注入主体仅用于构建共同输入及合成测试，记录必须带明确来源；D 组使用 C 组封存图仅校验治理，不重构候选事实。

## 3. 交付物

| 路径 | 内容 |
|---|---|
| `e02/src/ingest.py` | `load_product_rows`、`build_snapshot`、`build_subject_graph`（含校验）、CLI 入口（--csv/--cohort/--out） |
| `e02/tests/test_ingest.py` | 确定性、截断检测、孤儿/环/数量负控、正控图 |
| `e02/reports/snapshot_manifest.json` | 首次真实导入产物（cohort 80）：snapshot_id、manifest_sha256、逐源文件字节 hash、逐字段记录数，对账 T01 清单 |
| `evidence.jsonl`（快照输出集内） | 证据记录导入产物（来源索引、记录校验），兑现 identity_evidence_ids 存在性检查（C012-07） |

## 4. 确定性快照定义

- 记录排序：products 按 product_id；source_records 按 (product_id, 字段序 title→description→specifications)；subjects 按 subject_id。
- source_id 派生：`{product_id}:{field}`（field ∈ title/description/specifications）。
- 两层哈希（C012-03）：`snapshot_id` 绑定完整规范化输入记录及导入契约，覆盖 {schema_version, canonicalization_version=v1, ingest_policy_version=v1, products_sha256, source_records_sha256, subjects_sha256, evidence_sha256}，各记录集哈希覆盖完整规范化有效载荷（非仅 ID）；`manifest_sha256` 绑定快照 ID、原始文件字节哈希、导入版本与各输出文件哈希。计算快照哈希时排除 snapshot_id 等循环依赖字段；JSONL 统一 UTF-8、LF 换行、确定性排序；禁止运行时随机 ID 与当前时间进入确定性记录内容，来源时间与导入运行时间分开记录。
- 截断检测不依赖快照哈希重复一致（C012-05）：另行以独立读取路径逐商品逐字段核对源 CSV 原文（码点长度 + UTF-8 哈希 + 完整文本），与导入产物 raw_text 逐字比对；负控含尾部/首部截断、多语言字符损坏、换行与空白修改。
- 输出 JSONL 每行一个对象、键序稳定（sort_keys），文件字节级确定。
- 导入只读 E01 冻结输入（AutoPKG csv + cohort manifest），不写回 E01。

## 5. 主体图规则

- 根：PRODUCT 主体 parent_id=null 合法；其余主体的 parent_id 必须指向图中存在的 subject。
- 环检测：三色 DFS（当前递归路径重复访问判环，历史访问过不判环），自环与多节点环均记 `E_CYCLE`。
- 孤儿：parent_id 指向不存在主体或 identity_evidence_ids 指向不存在证据 → `E_ORPHAN`。
- 完整性（C012-04）：主体 ID 快照内唯一（字典索引前先查重，重复记 `E_ORPHAN` 类拒绝）；每件商品恰好一个 PRODUCT 根节点（多根/缺根拒绝）；根节点 parent_id 必须为 null；禁止跨 product_id 挂接父子；每主体必须可追溯至所属商品根（可达性）；VARIANT 为备选主体，与组成关系分离，不参与数量累加；identity_evidence 引用须存在且归属正确商品。
- 数量复算（C012-02，递归定义）：quantity 语义 = 每个父包装实例所包含的当前子主体实例数量。`total_units(root, unit)` 沿组成路径递归：同层同单位并列分支求和、跨层级沿路径相乘（例：1 箱含 4 提、每提 6 瓶 → 24 瓶，非 4+6）；不同计数单位（瓶/袋/箱）不得直接相加；VARIANT 备选主体不累加；必要数量/单位/组成未知时返回 null+原因，不生成推测值；无 PACKAGE 时仅当 PRODUCT.quantity 有明确证据、明确计数单位且与目标语义一致才回落，否则 UNKNOWN。PACKAGE quantity 已知须为正整数，负/零记 `E_QUANTITY`。
- 错误码新增：`E_ORPHAN`、`E_CYCLE`、`E_QUANTITY`（登记入 §7 与 T04 错误码表增补行）。

## 6. 与 T04 校验器的关系

每条 source_record/product/subject 先过 T04 `validate_record`（结构/Decimal/枚举层）；图级检查在本任务实现。`validate_batch` 输出区分三段独立状态 `record_validation` / `reference_existence` / `graph_validation`，只有实际执行的段落可标 PASS，未执行的段落维持 NOT_CHECKED（TC05-11）；T04 既有 `not_checked: ["reference_existence"]` 字段由此扩展，接口向后兼容。

## 7. 验收（T05 gate）

1. 同输入两次构建 snapshot_id 与输出文件字节完全一致。
2. 独立源字段核对（C012-05）：独立读取路径逐商品逐字段比对源 CSV 原文与导入 raw_text（完整文本、码点长度、UTF-8 哈希三项一致）；负控含尾部/首部截断、多语言字符损坏、换行与空白修改（TC05-10：导入器稳定截断时独立核对失败）。快照哈希变化仅作变更信号，不作无截断证明。
3. 孤儿主体（parent 不存在）被拒；环形 parent 被拒；PACKAGE 数量复算与图声明一致。
4. 真实 cohort 80 导入成功，snapshot_manifest 与 T01 对账清单逐项可核（products=80、根主体=80；source_records 数按字段清单口径计算，80×3=240 仅当明确采用三字段口径时成立——字段清单核对为实施第一步，额外源字段保留或显式记录排除政策）。
5. E01 冻结字节未改动（SHA256SUMS 30/30 复验）。

## 8. 开放问题（GPT 评审）

- Q1：APPROVE_WITH_CHANGES — 字面 null 保留原文与缺失语义，归一仅限派生视图（C012-01，§2.1 已修订）。
- Q2：REJECT 现行求和/无条件回落 — 改递归组成计算（C012-02，§5 已修订）。
- Q3：APPROVE_WITH_CHANGES — 两层哈希覆盖完整规范化载荷（C012-03，§4 已修订）。
- Q4：APPROVE — T05 查存在性与归属，T10 查原文回验与语义支持。
- Q5：APPROVE — 可选 graph_checker，未执行检查维持 NOT_CHECKED。
- 附带 C012-04（图完整性约束）、C012-05（独立逐字核对）、C012-06（共同图/候选图分离）、C012-07（evidence 导入产物、三段状态、通用导入接口不硬编码 80、TESTED≠ACCEPTED）均已入册；负控增补 TC05-01~12。spec 直接冻结 HOLD，修订入册后进入 writing-plans。

## 自检记录

- 占位扫描：无 TBD；未决项显式列 Q1–Q5。
- 一致性：与 registry T05（依赖 T02/T04、主交付 src/ingest.py、验收同哈希/环与孤儿拒绝）一致；与 data_contract 主体/快照节一致。
- 范围：单模块 ingest.py + 一份真实快照清单，可由一份实施计划覆盖。
- 歧义：数量语义与 null 口径已显式写死（§5/§2.1）；Q2/Q4 已由 GPT-012 裁决并入册（§8）。
