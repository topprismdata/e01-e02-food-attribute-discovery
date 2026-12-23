# FEATURE_MAP — e01/e02 food-attribute discovery

Index only. Read it, then open the file it names. Do not scan the tree.

## Module entry points

| Path | Owns | Open it when |
| --- | --- | --- |
| `e01/screening_audit.py` | 400+100 筛选标签与精密度门禁 | 筛选状态/门禁数值异常 |
| `e01/cohort.py` | E01 家族分组与 pilot cohort | E01 划分争议 |
| `e01/check_a1.py` | A1 八项收口检查 | 阶段门禁判定 |
| `e02/src/ingest.py` | 确定性快照（两层哈希）+ 主体图 | 快照不一致/图校验 |
| `e02/src/ontology.py` | REF-N→T04 本体适配与换算 | 本体版本/单位问题 |
| `e02/src/contract_validator.py` + `e02/contracts/fact_schema.json` | 六对象契约与语义校验 | 契约拒绝误判 |
| `e02/src/arm_a.py` | A 臂固定词典规则抽取 | 抽取召回/误检 |
| `e02/src/arms_bc.py` | B/C 适配器（预算/重试/绑定） | 模型臂接口 |
| `e02/src/run_arms.py` | 三臂执行与 SHA 封存 | 候选完整性 |
| `e02/src/gate.py` | 确定性证据门禁 E0–E2 + PUBLISH/REVIEW/BLOCK 三态（KT 映射） | 事实裁决与拒绝原因 |
| `e02/src/evaluate.py` | 最大匹配评分 + NA 规则 | 评分口径争议 |
| `e02/src/stats_bootstrap.py` | 商品聚类 bootstrap + 配对差分（加权）+ 罕见事件单侧上界 | 演示指标不确定度 |
| `e02/src/stats_formal.py` | 正式分层家族聚类配对 bootstrap（F1 差/风险差、NA 零分母、单侧 Bonferroni 界、非劣性、相对风险 NA） | 正式实验统计推断 |
| `e02/src/formal_gates.py` | 协议 §5 正式联合闸门（三值 PASS/FAIL/NOT_EVALUABLE；C−B +5pp 与单侧界、相对风险≥50%、D 精确率/风险/召回非劣，全用保守界） | 正式实验放行判定 |
| `e02/src/demo.py` | 一键演示（抽取→门禁→评分→报告） | 演示复现 |
| `e02/src/manual_gen.py` | HTML 手册生成（读 metrics.json） | 手册数字同步 |
| `e02/src/cohort.py` | E02 DEV/EVAL/STRESS 分流 | 正式数据划分 |
| `e02/src/evolution.py` | 本体变更提案/审批/回滚（哈希绑定） | 变更授权争议 |
| `e02/src/impact.py` | 影响分析：依赖闭包+迁移+重发布+渠道视图 | 演进影响争议 |
| `e02/src/review_queue.py` | T22-lite 盲审队列（FP/FN byproduct） | 人工复核队列 |
| `e02/src/evaluate_ref_o_compat.py` | REF-O 历史兼容评分入口（别名） | 历史回归口径 |
| `e02/src/evaluate_ref_f.py` | REF-F 正式结构化评分入口（拒载不完整金标） | 正式评价口径 |
| `e02/src/verify_all.py` | 总验收编排（compile+全测+确定性+E01 SHA） | 一键复核 |
| `e02/src/dev_run.py` | 真实模型 DEV 运行器（B/C 封存 + D 派生 + REF-F 严格评分/cohort 家族/正式统计接线，DEV_NOT_FORMAL） | DEV 实验复现 |

## Data and solver contracts

| Contract | Where it lives | Invariant |
| --- | --- | --- |
| 快照确定性 | snapshot_manifest.json | 同输入同 snapshot_id，双跑字节一致 |
| REF-N 绑定 | reference_normative_freeze.json | 文件 sha256 与 freeze 一致才加载 |
| 本体三层批准 | ontology bundle | DRAFT_UNAPPROVED ≠ 正式评价许可 |
| 演示封存 | demo/run_manifest.json | 输出逐件 SHA 可验篡改 |
| 正式门禁 | e01/check_a1.py | 8/8 前正式评价 HOLD |

## Acceptance commands

| Command | Checks |
| --- | --- |
| `python3 -m e02.src.verify_all` | compile + 全测试 + 演示确定性 + E01 SHA |
| `python3 -m unittest discover -s e02/tests` | E02 全部单元/集成测试 |
| `python3 -m e01.check_a1` | A1 八项收口（当前 6/8） |
| `python3 -m e02.src.demo` | 一键演示与报告生成 |

Run the acceptance command after any change that moves a published number.
Numbers quoted in docs are regenerated from artifacts, never hand-edited.
