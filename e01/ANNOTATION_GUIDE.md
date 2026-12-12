# 人工审计标注指南（WP03，400 条主样本 + 100 条补充样本）

## 输入文件

- `audit_labels.csv`：400 行，四层（llm_kept 150 / llm_rejected 100 / rule_excluded 50 / not_hit 100）
- `audit_labels_supplement.csv`：100 行，两层（not_hit_thai 50 / not_hit_viet 50），与主样本分开统计，不并入主门禁

## 标注者须知

- 只看商品标题与规格文本（按 product_id 在两商品 CSV 中查原文），不要打开 `food_screening_results.jsonl` 看筛选结论，保持判定独立
- 类别定义与边界案例以 `food_scope.md` 为准（五类目标 + 酒精/宠物/补充剂单列保留类 + 边界判定表）

## 每行填写

| 列 | 填法 |
|---|---|
| human_state | INCLUDE（明确属目标五类食品）/ EXCLUDE（明确不属）/ UNCERTAIN（资料不足或边界争议） |
| minutes | 本行实际用时（分钟，数字） |
| annotator_id | 标注者代号 |
| note | 边界情形一句话说明（变体不清、酒精度存疑等） |

## 双人复核与裁决

- 至少 80 行填 second_state（由第二标注者独立判定，不得看第一人结论）
- 两人结论不一致的行必须填 adjudicated_state（第三人或指定专家裁决）
- 完成后运行：`python3 -m e01.screening_audit validate-labels`（期望 PASS：400/400 有标签、双人子集不少于 80、分歧行均有裁决）
- 再跑 `python3 -m e01.screening_audit gate` 写出 `screening_audit_stats.json`（期望 passed=true：保留集精确率不低于 95% 且 Wilson 下界不低于 90%）
