# WP08 收口运行手册（外部输入到位后一次执行）

前置状态：机制层已由 GPT-008 关闭（R003-04b CLOSED_SCOPED），测试 71/71，check_a1 为 5/8。
剩余三项外部输入全部到位后，在 D:/projects 下按序执行，不得跳步。

## 输入 1：筛选边界裁决（WP03）
- 工单：ADJUDICATION_WORKSHEET.md（保留集 22 条非 INCLUDE + 32 条分歧）。
- 先定边界品类政策（婴儿配方/食用油是否计入目标类），再逐条填 adjudicated_state。
- 应用后重跑：
  - python3 -m e01.screening_audit validate-labels
  - python3 -m e01.screening_audit gate
- 期望：precision_gate passed=true（errors 计数以 gate 输出为准，不预填结论）。

## 输入 2：双表人工/专家复核（R003-04c / R003-06）
- REF-O：reference_observable_human_review.csv 逐条填 human_decision（351 条）。
- REF-N：按 REVIEW_CHECKLIST.md 逐项复核 42 条规范定义，结论填入 reference_normative_freeze.json 的 expert_review=COMPLETE（须为真人/专家结论，LLM 判定不得冒充）。
- 随后将 REF-O freeze 的 human_review 改为 COMPLETE（真人确认 351 条语义后由复核人执行），并按复核结果用 merge_supplements/finalize 链重算条目、单位与正式分母（frozen_denominator 不再为 null）。

## 输入 3：负责人签核
- 按 g1_signoff_template.json 填真人与日期，生成 g1_signoff.json（decision=APPROVED，approver 为本人，本助手不代签）。
- 签核文件内 sha256 绑定 REF-N freeze、REF-O freeze、evaluation_protocol 三个文件（填签时现算，不抄旧值）。

## 收尾命令（按序）
1. python3 -m unittest discover -s e01/tests
2. python3 -c "from e01.manifest import write_sha256sums; print(write_sha256sums(r'D:\projects\e01'))"
3. python3 -m e01.check_a1
4. 期望 8/8 全 PASS 后在 SDD ledger 登记 A1 关闭；A2 仍须另行授权（G1 门禁），不得自动启动。
