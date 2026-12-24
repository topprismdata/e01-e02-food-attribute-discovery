# FEATURE_MAP — e01/e02 food-attribute discovery

Index only. Read it, then open the file it names. Do not scan the tree.

## Module entry points

| Path | Owns | Open it when |
| --- | --- | --- |
| `e01/screening_audit.py` | 400+100 筛选标签与精密度门禁 | 筛选状态/门禁数值异常 |
| `e01/cohort.py` | E01 家族分组与 pilot cohort | E01 划分争议 |
| `e01/check_a1.py` | A1 八项收口检查 | 阶段门禁判定 |
| `e01/manifest.py` | 源清单锁与 SHA256SUMS 检查点 | WP01 清单缺失/哈希不符 |
| `e01/dataset_audit.py` | WP01 数据集审计输出（manifest/频次/audit JSON） | 数据审计结果争议 |
| `e01/screening.py` | WP02/WP03 筛选协议校验 | 筛选状态异常 |
| `e01/reference.py` | REF-N/REF-O schema 校验与 freeze 哈希 | 引用集 schema/冻结争议 |
| `e01/build_refo.py` | WP06 REF-O 构建（关键词观察） | REF-O 溯源争议 |
| `e01/build_refo_v2.py` | WP06 REF-O v2（E1 证据门控） | REF-O 证据口径争议 |
| `e01/finalize_refo.py` | 应用 REF-O v2 语义确认裁决 | REF-O 冻结状态争议 |
| `e01/merge_supplements.py` | 合并补充证据进最终 REF-O | 补充证据争议 |
| `e01/patch_refn_v2.py` | 应用 REF-N v1→v2 修正 | REF-N 版本争议 |
| `e01/apply_adjudication.py` | 应用负责人确认的裁决 | 标注裁决争议 |
| `e01/apply_expert_review.py` | REF-N 具名专家复核校验/落盘 | 专家复核状态争议 |
| `e01/apply_ref_confirmation.py` | REF-O 人工复核校验/冻结 | REF-O 复核状态争议 |
| `e01/apply_signoff.py` | 生成 g1_signoff.json（负责人授权） | G1 签核状态争议 |
| `e01/reconcile_c007.py` | C007 去重/反证/分母对账 | C007 对账差异 |
| `e01/evaluation.py` | M01–M08 指标与显式分母 | 指标口径争议 |
| `e01/discovery_runner.py` | WP07 门控属性发现运行器（需 G1/B10b 冻结） | 正式运行门禁争议 |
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
