# T01 E01 真实资产与版本对账（E02-F Stage2 WP0）

生成方式：逐文件现算 SHA 与字段读取；不修改任何 E01 冻结字节。

## 版本绑定
- AutoPKG EXPECTED_HEAD (e01/check_a1.py): d0f15e3eb8eb3c870e404b5582b8c2a58b38b550
- E01 SHA256SUMS entries verified: 30 ok, 0 bad []

## 核心资产实测
| 资产 | 实测 | 冻结记录 | 状态 |
|---|---|---|---|
| REF-N normative entries | 42 lines | freeze expert_review=PENDING | HOLD |
| REF-O evidence final | 351 records | human_review=COMPLETE frozen_denominator=85 | PASS |
| REF-O entries all/dev/eval | 31/18/31 | eval_units_denom=85 | PASS |
| Screening gate | status=READY passed=True (check_a1 PASS) | precision_min=0.95 | PASS |
| Cohort | dev=24 eval=56 | 24/56 | PASS |
| Evaluation protocol | status=PROPOSED | APPROVED/FROZEN required | HOLD |

## HOLD / 缺口（显式登记，不阻断无依赖开发）
- REF-N expert_review=PENDING (named expert conclusions missing)
- g1_signoff.json missing (owner signoff pending)
- evaluation_protocol status=PROPOSED
- 外部模型传输授权未登记（T02 前置；真实原文禁外发）

## 结论
- T01 对账脚本与清单完成；带 HOLD 项推进。
- 正式评价维持 HOLD（需 REF-N 专家结论 + 负责人签核 + T02 授权）。
