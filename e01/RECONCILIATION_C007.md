# C007 核对说明（GPT E01-GPT-REVIEW-007 条件）

## C007-01 判定口径与去重审计
- 295 条机器候选 = 225 条非品牌 + 70 条品牌（KG 联结）。
- 151 ACCEPT / 39 REJECT / 35 RECLASSIFY 是非品牌 225 条的分布，不是 295 条的分布。
- 70 条 KG 品牌候选由 80 件商品的独立品牌判定（EXPLICIT 67）替代，分歧记录保留在判定文件中。
- 合并去重：151+35+67=253 条进入去重，去重键为 (product_id, attribute_id, source_field, span_start, span_end)，重复 28 条逐条登记于 `reference_observable_dedupe_audit.jsonl`，得 225 条。重建集合与主合并程序输出逐键断言一致。

## C007-02 总脂肪原文反证
- 1403154053.SG（EVAL, condiment_sauce）描述含 `Fat, total Approx. 0.8g`。
- 1392788557.PH（EVAL, grain_staple）描述含 `Fat 35.4g`（两处位置）与 `Fat 36g`。
- 同类严格营养标签全池扫描共 4 条命中，全部补录（reviewer_type=EXECUTOR_RULE_SCAN，review_decision=ADDED_C007_COUNTEREVIDENCE）。成因：EVAL 开放补查的输入描述被截断，未覆盖营养表段落。
- food.total_fat 移出未匹配清单。剩余 10 项未匹配仅登记为当前方法+标题补查未观察到，不证明完整原文不存在。

## C007-03 属性闭合与分母链
- 42 项属性闭合：条目 31 + 未匹配 10 + 结构性父属性 food.net_content 1。
- 分母链：71（机器 295 阶段）→ 62（GPT 语义合并 225 阶段）→ 83（零匹配+开放补查后）→ 85（C007 补脂肪后）。
- 单位差异逐行登记于 `reference_observable_eval_units_diff.csv`（71_TO_83 共 26 行、83_TO_CURRENT 共 2 行，即 condiment_sauce 与 grain_staple 两类的 food.total_fat 单位新增为有效）。
- frozen_denominator=null；evidence_review_status=LLM_REVIEWED；human_validation_status=OPEN。

当前最终证据 351 条，人工复核工单 `reference_observable_human_review.csv` 已同步为 351 行。
