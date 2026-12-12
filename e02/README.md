# E02-F 命名空间

第二阶段（E02-F）研发代码命名空间。E01 冻结字节与 GPT 封包目录只读，不得写入。

- `contracts/fact_schema.json`：核心契约 schema（DEV 草案 `e02-draft-0.1`，DEV 验证后冻结，改版升号）
- `src/contract_validator.py`：纯 Python 记录级校验器（零新增依赖）
- `tests/`：正负控测试；运行：`cd /d/projects && python3 -m unittest discover -s e02/tests -v`

授权边界（T02 本地默认）：仅合成/DEV 数据，真实原文禁止外发至外部服务。
