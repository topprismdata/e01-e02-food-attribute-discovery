# E02-F 可演示系统指南

状态：DEV_NOT_FORMAL（正式评价 HOLD：REF-N 专家复核与负责人签核未完成，WP08）。

## 架构

```mermaid
flowchart LR
    A[AutoPKG 商品源数据 + E01 cohort 80] --> B[T05 确定性快照 snapshot_id]
    B --> C[T06 本体适配 REF-N v2 草案]
    C --> D[T07 Arm A 规则抽取]
    C --> E[T08 Arm B/C 适配器 本地 stub]
    D --> F[T09 执行器封存]
    E --> F
    F --> G[T10 确定性证据门禁 三态裁决]
    G --> H[T11 独立评分 事实级最大匹配]
    H --> I[T12 Bootstrap 区间 1000次]
    I --> J[演示报告 MD/HTML + 运行清单]
```

## 一键运行

```bash
cd /d/projects
python3 -m e02.src.ingest --csv AutoPKG/data/lazada_autopkg_product_data_file_path.csv --cohort e01/pilot_cohort_manifest.json --evidence e01/reference_observable_evidence_final.jsonl --out-dir e02/reports/snapshot_cohort80
python3 -m e02.src.ontology
python3 -m e02.src.demo
python3 -m unittest discover -s e02/tests
```

## 输出映射

| 阶段 | 产物 |
|---|---|
| 快照 | `e02/reports/snapshot_cohort80/`（products/source_records/subjects/evidence.jsonl + snapshot_manifest.json） |
| 本体 | `e02/reports/ontology_adapter_report.json`（42 条，三层状态 PENDING/DRAFT_UNAPPROVED/HOLD） |
| 演示 | `e02/reports/demo/`（facts.jsonl、evidence_arm_a.jsonl、metrics.json、DEMO_REPORT.md、index.html、run_manifest.json、executor/ 三臂封存） |
| 执行器独立运行 | `e02/reports/executor_demo/`（三臂封存清单） |

## 当前演示指标（cohort80，Arm A 规则基线）

- 配对层：TP=262 pred=352 gold=345，P=0.7443 R=0.7594 F1=0.7518
- 值层：value TP=134，P=0.3807 R=0.3884 F1=0.3845
- Bootstrap 95% CI：P [0.698, 0.789]，R [0.698, 0.818]，F1 [0.710, 0.790]
- 门禁三态：PUBLISH 214 / REVIEW 162 / BLOCK 39（语义去重，重复证据聚合）；完整事实评分 TP=95 pred=214 gold_units=350，P=0.4439 R=0.2714 F1=0.3369；三臂封存 sealed_ok=true
- 品牌词典：12810 条，sha256=f8af1ba9…（完整哈希见 metrics.json 的 `brand_lexicon_sha256`）

## 已知差距（演示口径）

- 品牌经 KG 词典连接（12810 条，哈希钉住，缺失时 metrics 显式标记）；flavor/包装/体积类为已知弱项
- B/C 适配器已要求完整事实契约（主体图可见、证据 occurrence 绑定、T04 校验）；演示提供方仍为本地 stub，真实模型接线需 T02 另行授权（默认真实原文不外发）
- REF-F 独立参考（T13–T16）与正式四组对照（T17–T19）未启动，依赖 WP08 关闭与数据授权

## 不变性

同输入同快照哈希；三臂输出逐件 SHA 封存可验篡改；E01 冻结字节全程只读（SHA256SUMS 30/30 复验）。
