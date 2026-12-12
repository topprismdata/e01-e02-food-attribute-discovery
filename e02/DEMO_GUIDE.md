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
    F --> G[T10-lite 证据门禁回验]
    G --> H[T11-lite 配对+值层评分]
    H --> I[T12-lite Bootstrap 区间]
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

- 配对层：TP=100 pred=130 gold=345，P=0.7692 R=0.2899 F1=0.4211
- 值层：value TP=87，P=0.6692 R=0.2522 F1=0.3663
- Bootstrap 95% CI：P [0.695, 0.837]，R [0.238, 0.348]，F1 [0.361, 0.485]
- 门禁：138 kept / 0 rejected；三臂封存 sealed_ok=true

## 已知差距（演示口径）

- Arm A 无品牌规则（品牌金标 67，recall 0）；flavor/包装/体积类覆盖低，属词典下一轮扩展点
- B/C 臂当前为本地 stub 提供方；真实模型接线需 T02 另行授权（默认真实原文不外发）
- REF-F 独立参考（T13–T16）与正式四组对照（T17–T19）未启动，依赖 WP08 关闭与数据授权

## 不变性

同输入同快照哈希；三臂输出逐件 SHA 封存可验篡改；E01 冻结字节全程只读（SHA256SUMS 30/30 复验）。
