# E02-F 命名空间

第二阶段（E02-F）研发代码命名空间。E01 冻结字节与 GPT 封包目录只读，不得写入。

- `contracts/fact_schema.json`：核心契约 schema（DEV 草案 `e02-draft-0.1`，DEV 验证后冻结，改版升号）
- `src/contract_validator.py`：纯 Python 记录级校验器（零新增依赖）
- `tests/`：正负控测试；运行：`cd /d/projects && python3 -m unittest discover -s e02/tests -v`
- `src/`：`ingest` 快照与主体图、`ontology` 本体适配、`arm_a` 规则基线、`arms_bc` B/C 适配器（完整契约）、`run_arms` 执行器与封存校验、`gate` 三态证据门禁、`evaluate` 事实级评分、`stats_bootstrap` 演示统计区间、`stats_formal` 正式分层家族聚类推断、`cohort` 家族分流、`evolution`/`impact` 本体演进与影响分析、`review_queue` 盲审队列、`demo` 一键演示、`manual_gen` HTML 手册生成、`verify_all` 总验收门禁
- 文档：`DEMO_GUIDE.md`（运行与指标）、`DEMO_MANUAL.html`（生成手册，改 `src/manual_gen.py` 后重跑生成）、`docs/annotation_guideline.md`（标注指南草案）

授权边界（T02 本地默认）：仅合成/DEV 数据，真实原文禁止外发至外部服务。
