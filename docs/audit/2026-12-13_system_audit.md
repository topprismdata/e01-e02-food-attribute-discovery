# E01–E02 系统完整检查审计（2026-12-13）

基线提交：`464e90e`。方法：superpowers 三轮审查（架构 / 需求满足度 / 完整性）+ pstack 五轮运行时验证（FEATURE_MAP 路由 → 实测证据 → 缺陷冻结 → 三段证据报告）。

## 裁决摘要

| 维度 | 裁决 |
|---|---|
| 系统设计架构 | APPROVE_WITH_CHANGES（本轮已修 FEATURE_MAP 漂移与硬编码 CLI 路径） |
| 功能需求满足度 | PARTIAL_PASS（E01 WP01–07、E02 T04–T22-lite 与 NF01–NF12 已实现；WP08 签核、REF-F 数据、真实模型运行未完成） |
| 完整性 | PARTIAL_PASS（演示与核心引擎闭环完整；正式实验链前置项缺失见第三节） |
| 正式实验冻结 | HOLD（不变） |

## 第一轮：设计与架构

- 模块规模：`e02/src` 19 个模块共 3573 行，无 TODO/FIXME/NotImplemented（grep 实测 0）。
- 管线链（`demo.py` 实测调用序）：`build_snapshot → extract_facts(Arm A) → run_executor(三臂封存) → gate_tiers → evaluate_facts → bootstrap_ci → build_review_queue → verify_sealed`，与 FEATURE_MAP 契约表（快照确定性、REF-N 哈希绑定、封存 SHA）逐项对应。
- 契约层：`fact_schema.json` 10 个 defs（candidate_fact/evidence/basis/subject/product/source_record/ontology/common_metadata/decimal_string/evidence_link）；校验器 `contract_validator.py` 与 schema 同步（candidate_id/semantic_fact_key/duplicate_candidate_ids 均已入白名单）。
- 不变量：G1 身份、G2 表示等价、G3 证据作用域、G4 授权、G5 演进一致、G6 下游一致，由 `test_core_e2e.py` 端到端覆盖；NF 批次后 Canonical IR（`normalize_fact`/`semantic_proposition_key`）为唯一规范入口。
- 发现并已修：
  1. FEATURE_MAP 缺 6 个模块行（evolution/impact/review_queue/evaluate_ref_f/evaluate_ref_o_compat/verify_all）→ 本轮补齐。
  2. `cohort.py`/`manual_gen.py`/`ontology.py` 的 `__main__` 默认路径硬编码 `D:/projects/...` 共 7 处 → 本轮改为 `__file__` 派生根路径。
  3. 双路径导入（`from x import` / `from e02.src.x import` try-except）遍布各模块：保证脚本/包双模式可跑，代价是样板重复；保留（兼容既成运行模式），列为已知气味。
- 状态源分歧（仅记录）：`e01/stage2_v1/.../task_registry.json` 的 T01–T23 状态为 NOT_STARTED（上游任务定义载体）；执行状态以 `.superpowers/sdd/*/progress.md` 与 `check_a1` 为准。不修改上游冻结注册表。

## 第二轮：功能需求满足度

| 需求源 | 状态 | 证据 |
|---|---|---|
| E01 WP01–WP07 | 完成 | check_a1：artifacts 12/12、SHA 30/30、screening gate PASS、cohort 零交叉（dev24/eval56） |
| E01 WP08 / G1 签核 | 未完成（真人） | check_a1 6/8：REF-N expert_review=PENDING、g1_signoff.json 缺失 |
| E02 T04–T06 契约/快照/本体 | 完成 | T04/T05/T06 task_result.json + 测试 |
| E02 T07–T11 抽取/模型臂/执行器/门禁/评分 | 完成（演示口径） | demo 指标 TP262/P0.7443/R0.7594/F1 0.7518；executor 三臂封存 verify_sealed |
| E02 T13/T14/T20/T21/T22-lite | 完成 | cohort 联合建图、标注指南、evolution/impact/review_queue |
| KT01–KT25 验收负控 | 25/25 在测试名中显式引用（2026-12-24 补记） | 新增 `e02/tests/test_kt_acceptance.py` 覆盖 KT06（双基准列与交换值拒绝）、KT07（48×220mL=10560mL COMPUTED 事实+袋/箱不同主体）、KT10（quote/span/hash/product 篡改拦截）、KT12（关键词无数字支持入 REVIEW）、KT22（冻结后改产物+刷新 manifest 哈希仍被外部锚点拒绝）、KT24（零事件非退化单侧上界）、KT25（部分失败重试保留样本并计成本） |
| NF01–NF12 冻结负控 | 完成 | test_canonical_ir.py 13 测试全绿（见 pstack V1） |
| REF-F 正式评分入口 | 完成（模块就绪） | evaluate_ref_f 拒载 REF-O 式金标（NF12 测试） |

## 第三轮：完整性缺口

| 缺口 | 状态 | 说明 |
|---|---|---|
| REF-F 独立标注数据集 | 不存在 | 评分器就绪，无数据；正式评价分母不可得 |
| 真实模型提供方与运行 | 已接线（待授权运行，2026-12-23 补记） | `LocalCompatProvider`（仅 localhost）+ `dev_run`（REF-O 诊断/REF-F 严格评分/cohort 家族/正式统计）；此前误启本地 llama 已停止，实际运行等用户授权端点 |
| 正式分层家族统计引擎 | 已实现（2026-12-23 补记） | `e02/src/stats_formal.py`：分层家族聚类配对 bootstrap、零分母 NA、单侧 Bonferroni 界、非劣性闸门、C 风险=0 相对改善 NA；负控 8 项在 `test_stats_formal.py` |
| 协议 §5 正式判定闸门 | 已实现（2026-12-23 补记） | `e02/src/formal_gates.py`：三值 PASS/FAIL/NOT_EVALUABLE 联合交集（C−B +5pp/单侧界>0、C−D 风险下界>0、相对风险≥50%（C=0 为 NOT_EVALUABLE）、D 精确率下界≥95%、D 风险上界≤2%、D 召回损失下界≥−3pp，全用保守界）；负控 11 项在 `test_formal_gates.py` |
| 正式 cohort | 空（按设计） | E01 历史池全污染排除，dev/eval/stress = 0/0/0；待新样本池 |
| 开放世界属性发现实验 | 未实现 | EXP04 演进（新增/合并/细分）模块存在；“隐藏属性再发现”受控实验未建 |
| 下游 PXM/SKU Library 消费 | 未实现 | 协议明确排除于当前阶段；channel view 仅为内部视图契约 |
| 公开数据授权 | OPEN | 仓库仍 public，与内部 rights.json 冲突（用户已指示暂不处理） |
| WP08 人工签核 | 未完成 | 见第二轮 |

## pstack 五轮验证（运行时证据）

| 轮 | 命令 | 结果 |
|---|---|---|
| V1 全测试 | `unittest discover e01/tests` / `e02/tests` | 81/81 OK；240/240 OK |
| V2 总验收 | `python3 -m e02.src.verify_all` | VERIFY_ALL PASS（compile+全测+演示确定性+E01 SHA 30/30） |
| V3 确定性双跑 | demo 连跑两次比 sha256 | metrics.json `80599803…` 两次一致；facts.jsonl `886a9a46…` 两次一致 |
| V4 阶段门禁 | `python3 -m e01.check_a1` | 6/8 PASS（两 FAIL 均为真人输入）；formal cohort 0/0/0 符合设计 |
| V5 静态完整性 | grep TODO/硬编码/测试文件数 | TODO 0；测试文件 32；硬编码路径 7 处→本轮修 0（复验见提交后测试） |

## 三段证据（pstack Step 4）

1. **根因与复现**：本轮非缺陷修复轮；两项定位发现为文档漂移（FEATURE_MAP 缺 6 模块，`grep` AST 对比实测）与 CLI 默认路径硬编码（`grep -rn "D:/projects" e02/src/*.py` 命中 7 处）。
2. **前后对比**：修前 FEATURE_MAP 模块覆盖 13/19、硬编码 7 处；修后 19/19、0 处；全测量由 V1–V5 复跑确认（240/240、VERIFY_ALL PASS、双跑哈希一致）。
3. **未覆盖边界**：真实模型运行（未授权启动）、REF-F 数据、正式统计引擎、WP08 真人结论、跨操作系统/ Python 版本可移植性（仅 Windows + Python 3.14 实测）、4GB GPU 本地推理路径。

## 结论

演示系统与核心治理引擎（Canonical IR + 三态门禁 + 封存 + 演进闭环）达到可冻结评审的程度；正式研究冻结仍 HOLD，待 WP08 签核、REF-F 数据、真实模型 DEV 三项前置。下一轮最高价值动作不变：Canonical IR 之外不再扩功能，先取得 REF-F 与真实模型证据面。
