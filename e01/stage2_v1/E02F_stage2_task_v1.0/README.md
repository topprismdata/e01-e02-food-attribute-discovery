# E02-F 第二阶段完整研发与实验任务包 v1.0

日期：2026-12-12 | 任务下达稿 / PROPOSED | 研发 GO，正式评价 HOLD

## 执行入口
1. 先读 `AGENT_TASK.md`，再读 `docs/01_protocol.md`、`docs/02_work_packages.md`、`docs/03_acceptance.md`、`docs/04_design_feedback.md`。
2. `contracts/task_registry.json` 是任务依赖及验收索引；`contracts/experiment_plan.json` 是拟议实验配置（未冻结）。`contracts/data_contract.md` 是接口草案。`templates/` 是空白记录模板，不是证据或签核。
3. `baseline/E02F_dev_v0.1.zip` 是上一轮原样继承的离线代码包；内置12个烟测并不代表正式能力验证。`baseline/experiment_protocol.v0.1.md` 为原协议原文。
4. `python tools/check_package.py` 检查本任务包文件哈希、任务DAG、模板未签核状态；`python -m unittest discover -s tests -v` 复验任务包检查器。检查器不是生产门禁，不能授权正式实验。
5. 承接方首先执行 T01–T03，提交资产清单、差异及授权范围，再按依赖推进。缺真实资产时可继续隔离的合成开发，不得生成虚假真值或签核。

## 当前状态
- E01最后可见负责人报告：REF-N v2 42项，REF-O 351条证据/85个类型×属性单位，76/76测试，A1 6/8；REF-N专家及G1签核未见最终材料，A2正式结果未取得。用户已同意继续开发；这不是对正式评价的授权。
- 本包为完整任务定义、验收契约与原型继承件，非完整产品或已完成实验。未连接原仓、未导入真实数据、未运行真实模型。
- 所有新实验门槛、规模及预算均为待负责人批准的拟议值。旧冻结文件不得覆盖；本包不修改原仓库。
