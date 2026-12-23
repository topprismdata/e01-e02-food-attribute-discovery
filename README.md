# 食品属性发现系统（E01 + E02-F 演示系统）

从 Lazada AutoPKG 商品数据出发，完成食品筛选、本体规范（REF-N）、可观察参考集（REF-O）构建，并在此之上建成确定性可复现的二期演示系统（E02-F）：快照 → 本体适配 → 三臂事实抽取 → 证据门禁 → 独立评分 → 统计区间 → 可视化报告。

状态：演示口径 DEV_NOT_FORMAL。正式评价 HOLD——E01 A1 收口差 REF-N 具名专家复核与负责人签核（WP08）两项真人输入；E02 正式实验前置中独立 REF-F 数据与真实模型四臂运行仍未完成（正式分层家族聚类统计引擎 `stats_formal.py` 已实现并通过负控）。演示链由自动门禁守护（verify_all）。

## 快速启动

```bash
cd /d/projects
python3 -m e02.src.verify_all     # 总验收门禁：编译 + 全部测试 + 演示确定性 + E01 哈希
python3 -m e02.src.demo           # 一键演示：抽取→门禁→评分→报告+运行清单
python3 -m e02.src.manual_gen     # 重新生成 DEMO_MANUAL.html 手册
```

演示报告：`e02/reports/demo/index.html`（运行 demo 后生成）；系统手册：`e02/DEMO_MANUAL.html`。

## 架构

```mermaid
flowchart LR
    A[AutoPKG 源数据 + E01 cohort] --> B[T05 确定性快照]
    B --> C[T06 本体适配 REF-N v2 草案]
    C --> D[T07 Arm A 规则抽取]
    C --> E[T08 Arm B/C 适配器]
    D --> F[T09 执行器封存]
    E --> F
    F --> G[T10 确定性证据门禁]
    G --> H[T11 最大匹配评分]
    H --> I[T12 Bootstrap 区间]
    I --> J[报告与运行清单]
```

## 目录

| 路径 | 内容 |
|---|---|
| `e01/` | 一期：数据审计、筛选门禁（通过）、REF-N v2、REF-O（351 条负责人确认证据）、评估协议、收口检查 |
| `e02/src/` | 二期：contracts 校验器、ingest 快照、ontology 适配、arm_a 规则、arms_bc 适配器、run_arms 执行器、gate 门禁、evaluate 评分、stats_bootstrap、demo 运行器、cohort 分流、verify_all 门禁 |
| `e02/reports/` | 快照、本体适配报告、演示产物（facts/metrics/HTML/运行清单/三臂封存） |
| `e02/docs/annotation_guideline.md` | REF-F 独立标注契约（草案） |
| `FEATURE_MAP.md` | 模块索引、契约与验收命令（先读这个再定位代码） |
| `e02/DEMO_GUIDE.md` | 演示指南 |
| `docs/superpowers/` | 设计 spec 与实施计划（T04–T06） |

## 当前演示指标（cohort 80，Arm A 规则基线，演示口径）

- 配对层：TP=235 pred=310 gold=345，P=0.7581 R=0.6812 F1=0.7176（Round 3 后；Round 4 后以 demo/metrics.json 为准）
- 历史里程：Round 4 扩增后 TP=262，P=0.7443 R=0.7594 F1=0.7518
- 当前完整事实口径：ASSERTED TP=95 pred=214 gold_units=350，P=0.4439 R=0.2714 F1=0.3369；门禁三态 PUBLISH 214 / REVIEW 162 / BLOCK 39（BLOCK 为门禁语义去重拦截的同命题重复候选，证据已聚合至主候选；旧 45.03% 为评分器修复前口径，已撤回）
- Bootstrap 95% CI、逐属性表、门禁三态与完整事实评分、品牌词典 SHA256：见 `e02/reports/demo/metrics.json` 与 `e02/DEMO_MANUAL.html`

## 边界

- 正式评价：HOLD。须 REF-N 具名专家结论（`e01/reference_normative_expert_review.csv`）+ 负责人签核（`e01/g1_signoff_template.json`）后，按 `e01/WP08_CLOSEOUT_RUNBOOK.md` 收口至 8/8。
- 数据授权：本地默认（T02），真实原文禁止外发；B/C 臂当前为本地 stub，真实模型接线需另行授权。
- 独立参考 REF-F（T15/T16）需具名独立标注人员，尚未执行；演示金标为 E01 REF-O（负责人确认版）。

## 验证

```bash
python3 -m unittest discover -s e02/tests   # 145 项
python3 -m e01.check_a1                     # A1 收口检查（当前 6/8，两红为真人输入）
python3 -m e02.src.verify_all               # 总门禁（编译+测试+确定性+E01 哈希）
```

## 数据来源

商品与图谱数据来自 `AutoPKG/` 子仓（Product-Understanding-Lazada-Alibaba/AutoPKG，上游仓库，本仓库通过 .gitignore 排除该目录）。标注与评分产物为本项目自产。
