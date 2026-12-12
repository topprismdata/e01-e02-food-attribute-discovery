# REF 复核清单（WP04/WP06 人工复核）

## REF-N 专家复核（B11b）→ `reference_normative_freeze.json.expert_review`

- [ ] 42 条属性的十二字段齐备（实测 `reference_normative.jsonl` = 42 行，`expert_review` 当前 PENDING），definition 语义准确（重点：Total Sugars 对 Added Sugars、Sodium 对 Salt Content 的口径区分）
- [x] 机器预检（2026-12-12）：42 条核心字段无缺项；26 个 Text/Enum 属性 unit/measurement_basis 为空（非数值属性结构常态，空值与 NONE 哨兵的词汇取舍请专家裁定）；data_type 分布 Decimal 15 / Integer 1 / Text 25 / Enum 1；requirement_level 分布 required 1 / conditional 35 / extended 6
- [ ] 数值型属性 unit 与 measurement_basis 与来源字段一致（USDA/OFF/GS1 词汇核对）
- [ ] not_equivalent_to 六对困难语义（Brand-Manufacturer、Net Mass-Total Weight、Total Sugars-Added Sugars、Sodium-Salt Content、Flavor-Key Ingredient、Milk Ingredient-Milk Flavor）双向登记无误（机器预检：六对均已双向登记，2026-12-12 实测）
- [ ] requirement_level（必需/条件适用/扩展）标注合理，低价值属性不硬凑数量
- [ ] 复核无误后把 `expert_review` 改为 `COMPLETE`（改任何条目须同步更新该文件中 sha256 字段为新文件哈希）

## REF-O 人工复核（B11c）→ `reference_observable_freeze.json.human_review`
现状（freeze 实测）：`human_review` 已 COMPLETE、`frozen_denominator=85`，以下各条已满足，仅作依据存档；条目再变更须同步 `output_sha256` 并重跑 SHA256SUMS。

- [ ] 抽查至少 10 条 observed_spans：片段必须真实出现在对应 evidence 商品的标题/描述/规格中
- [ ] 重点核 food.brand：当前证据覆盖全部 80 商品、仅 3 条 spans，确认标题确含品牌成分，无据者应从该条 evidence 中剔除并重算哈希
- [ ] 确认未匹配属性（以 freeze 文件 unmatched_attributes 为准）确实在 80 商品文本中无可观察证据
- [ ] 复核无误后把 `human_review` 改为 `COMPLETE`（改任何条目须同步更新 output_sha256）

两份文件改 COMPLETE 前，`check_a1` 的 reference 组保持红灯，这是设计行为（I1 修复后门禁）。
