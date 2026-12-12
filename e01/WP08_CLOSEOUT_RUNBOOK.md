# WP08 收口运行手册（外部输入到位后一次执行）

前置状态（实测刷新）：机制层已由 GPT-008 关闭（R003-04b CLOSED_SCOPED），e01 测试 81/81，check_a1 为 6/8——仅剩 reference_valid（REF-N expert_review=PENDING）与 signoff（g1_signoff.json 缺失）两项真人输入未关闭。
剩余两项外部输入全部到位后，在 D:/projects 下按序执行，不得跳步。

## 已完成：筛选边界裁决（WP03）
- screening_gate 已 PASS（check_a1 实测：results=36927，precision_gate passed=true），本节不再执行；仅当后续标签变更时按原命令复验：`python3 -m e01.screening_audit validate-labels` 与 `gate`，errors 计数以 gate 输出为准，不预填结论。

## 输入 2：双表人工/专家复核（R003-04c / R003-06）
- REF-O（已完成，freeze 实测）：`human_review=COMPLETE`、`frozen_denominator=85`，check_a1 该段已 PASS；仅当条目再变更时，才需按 merge_supplements/finalize 链重算条目、单位与正式分母并同步 `output_sha256`。
- REF-N：按 REVIEW_CHECKLIST.md 逐项复核 42 条规范定义，结论填入 reference_normative_freeze.json 的 expert_review=COMPLETE（须为真人/专家结论，LLM 判定不得冒充）。
- 若复核修改 REF-N 条目，须同步更新 freeze 文件的 sha256 字段为新 jsonl 哈希，并重跑收尾命令第 2 步刷新 SHA256SUMS；check_a1 会对双 freeze 的 sha 与 COMPLETE 状态做终检。

## 输入 3：负责人签核
- 按 g1_signoff_template.json 填真人与日期，生成 g1_signoff.json（decision=APPROVED，approver 为本人，本助手不代签）。
- 签核文件内 sha256 绑定 REF-N freeze、REF-O freeze、evaluation_protocol 三个文件（填签时现算，不抄旧值）。

## 收尾命令（按序）
1. python3 -m unittest discover -s e01/tests
2. python3 -c "from e01.manifest import write_sha256sums; print(write_sha256sums(r'D:\projects\e01'))"
3. python3 -m e01.check_a1
4. 期望 8/8 全 PASS 后在 SDD ledger 登记 A1 关闭；A2 仍须另行授权（G1 门禁），不得自动启动。
