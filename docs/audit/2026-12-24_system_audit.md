# E01–E02 系统完整检查审计（2026-12-24 复审计）

基线提交：`d6e1ae4`。方法：superpowers 三轮审查（系统设计架构 / 功能需求满足度 / 完整性）+ pstack 五轮运行时验证（FEATURE_MAP 路由 → 实测证据 → 缺陷冻结 → 三段证据报告）。

## 裁决摘要

| 维度 | 裁决 |
|---|---|
| 系统设计架构 | PASS（结构、契约、不变量与 FEATURE_MAP 一致；无新增架构缺陷） |
| 功能需求满足度 | PARTIAL_PASS（E01 WP01–07、E02 T04–T22-lite、KT01–25、NF01–12、正式统计与联合闸门均就绪；WP08 真人签核、REF-F 数据、真实模型实际运行未完成） |
| 完整性 | PARTIAL_PASS（演示闭环与正式前置模块完整；正式数据、真实运行、开放世界发现实验缺失见第三节） |
| 正式实验冻结 | HOLD（不变） |

## 第一轮：系统设计与架构

- 模块规模：`e02/src` 22 个源码文件（含 `__init__.py`，即 21 个入口模块）共 4202 行；`e02/tests` 36 个测试文件，`e01/tests` 9 个；无 TODO/FIXME/NotImplemented（grep 实测 0）。
- FEATURE_MAP 路由：`e02/src` 的 21 个入口模块均有 FEATURE_MAP 行；`e01/` 18 个源码文件在本轮补登 15 行后全部登记；无未登记模块。
- 管线链仍为 `build_snapshot → extract_facts → run_executor → gate_tiers → evaluate_facts → bootstrap_ci → build_review_queue → verify_sealed`；`demo/run_manifest.json` 的 `code_sha256` 含 22 个源码文件键（含 `__init__.py`），执行封存在 `executor/run_manifest.json`（`status=SEALED_DEMO` + 三臂逐产物 SHA）。
- 正式判定层新增/已接线：
  - `e02/src/stats_formal.py`：分层家族聚类配对 bootstrap、零分母 NA、单侧 Bonferroni 界、非劣性、相对风险 NA。
  - `e02/src/formal_gates.py`：三值 PASS/FAIL/NOT_EVALUABLE 联合交集，安全与非劣门禁全部消费单侧保守界。
  - `e02/src/dev_run.py`：真实模型 DEV 运行器，输出固定标记 `DEV_NOT_FORMAL`，REF-F 严格评分入口 `evaluate_ref_f` 拒载不完整金标。
- 不变量 G1–G6 与 Canonical IR 单一规范值入口已由 `test_core_e2e.py`、`test_canonical_ir.py`、`test_kt_acceptance.py` 覆盖；KT01–KT25 在测试名中 25/25 显式出现。
- 发现（本轮）：无代码级阻塞缺陷；`e02/src` 无硬编码 `D:/projects` 路径（grep 0）。`__init__.py` 未列 FEATURE_MAP 属预期（包标记，非入口）。

## 第二轮：功能需求满足度

| 需求源 | 状态 | 证据 |
|---|---|---|
| E01 WP01–WP07 | 完成 | `check_a1`：artifacts 12/12、SHA 30/30、screening gate PASS、cohort 零交叉（dev24/eval56） |
| E01 WP08 / G1 签核 | 未完成（真人） | `check_a1` 6/8：REF-N 42 条 `expert_review=PENDING`、`g1_signoff.json` 缺失；手册禁止代填/代签 |
| E02 T04–T06 契约/快照/本体 | 完成 | T04/T05/T06 task_result.json + 测试 |
| E02 T07–T11 抽取/模型臂/执行器/门禁/评分 | 完成（演示口径） | demo：三态 214/162/39，断言 TP=95/P=0.4439/R=0.2714/F1=0.3369；三臂封存 |
| E02 T13/T14/T20/T21/T22-lite | 完成 | cohort 联合建图、标注指南、evolution/impact/review_queue |
| KT01–KT25 负控 | 25/25 显式命名 | `test_kt_acceptance.py` 覆盖 KT06/07/10/12/22/24/25；其余在既有测试 |
| NF01–NF12 冻结负控 | 完成 | `test_canonical_ir.py` 13 测试全绿 |
| 协议 §5 正式统计与判定闸门 | 完成（模块就绪） | `test_stats_formal.py` 8 项、`test_formal_gates.py` 11 项；NA 闭合失败，C 风险=0 记 NOT_EVALUABLE |
| REF-F 正式评分入口 | 完成（模块就绪） | `evaluate_ref_f` 拒载 REF-O 式金标 |

## 第三轮：完整性缺口

| 缺口 | 状态 | 说明 |
|---|---|---|
| REF-F 独立标注数据集 | 不存在 | 评分器就绪，无独立金标数据；正式评价分母不可得 |
| 真实模型提供方运行 | 已接线（待授权运行） | `LocalCompatProvider` 仅允许 localhost；`dev_run` 可运行但未启动；输出 `DEV_NOT_FORMAL` |
| 正式 cohort | 空（按设计） | E01 历史池全部排除：formal dev/eval/stress = 0/0/0；待新样本池 |
| 开放世界属性发现实验 | 未实现 | EXP04 演进模块（新增/合并/细分）存在；受控“隐藏属性再发现”实验未建 |
| 下游 PXM / SKU Library 消费 | 未实现 | 协议明确排除于当前阶段；channel view 仅为内部视图契约 |
| 公开数据授权 | OPEN（用户明确暂不处理） | 仓库 public 与 rights.json 记录不一致；已按指示不阻塞本轮 |
| WP08 人工签核 | 未完成 | 见第二轮 |

## pstack 五轮运行时验证（本轮实测）

每轮均独立执行：`e01/tests`、`e02/tests`、`e02.src.verify_all`、`e01.check_a1`。

| 轮 | e01 | e02 | verify_all | check_a1 |
|---|---|---|---|---|
| V1 | 81/81 OK | 274/274 OK | PASS（determinism PASS，SHA 30/30） | 6/8 |
| V2 | 81/81 OK | 274/274 OK | PASS（determinism PASS，SHA 30/30） | 6/8 |
| V3 | 81/81 OK | 274/274 OK | PASS（determinism PASS，SHA 30/30） | 6/8 |
| V4 | 81/81 OK | 274/274 OK | PASS（determinism PASS，SHA 30/30） | 6/8 |
| V5 | 81/81 OK | 274/274 OK | PASS（determinism PASS，SHA 30/30） | 6/8 |

附加核查：formal cohort dev/eval/stress = 0/0/0（设计预期）；`e02/src` 硬编码 `D:/projects` 计数 0。

## 结论

机器侧实现、契约、负控、统计与判定模块完整且五轮验证稳定；正式实验放行仍由两项真人输入与正式数据缺口阻断，本轮无新增代码整改项。
