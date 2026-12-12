# E02-F development starter v0.1

这是离线可运行的开发起点，不是完成的正式实验包，也不是用户原仓库的更新。

Python 3.10+，无第三方依赖。运行：

```sh
python -m unittest discover -s tests -v
python src/run_demo.py
python src/run_demo.py --formal  # 预期退出码2: HOLD
```

- `docs/experiment_protocol.md`：完整实验设计草案，待实际数据及DEV校准冻结。
- `config/protocol.json`：拟议配置及阻塞项。
- `config/ontology.demo.json`：虚拟小型属性契约，非REF-N。
- `src/engine.py`：证据原文/哈希回验、确定性示例门禁、一对一严格事实评分。
- `src/run_demo.py`：3个合成商品、手工A/B/C候选，D仅过滤C；不是模型对照结果。
- `tests/test_engine.py`：离线回归测试。
- `demo/smoke_result.json`：合成烟测结果。

正式实验未执行。不得使用本包的合成结果对外宣称架构增量。接入真实E01版本文件、AutoPKG、独立REF-F和实际模型后，需要扩展契约/评分、验证分层家族抽样和统计计划，并由负责人冻结正式运行路径。
