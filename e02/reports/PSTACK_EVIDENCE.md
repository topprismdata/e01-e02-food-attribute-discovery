# pstack 证据报告（2026-12-12 补强）

## 1. 根因与复现（流程缺陷，非单点 bug）

| # | 缺陷 | 会话内实例 | 复现命令 |
|---|---|---|---|
| D1 | 无特征地图、靠扫描摸索入口 | T04–T06 前期多次全树探查 | `ls D:/projects` 后逐级定位 |
| D2 | 演示任务（T07–T14）跳过 spec/GPT 评审/终审链 | 词典扩增四轮无独立终审 | 对比 T04–T06 的 spec+GPT+reviewer 记录 |
| D3 | 编辑插入断语法靠肉眼发现（@@:after 插在 def 行后 ×3、`
| D3 | 编辑插入靠肉眼防错（@@:after 插在 def 行后共 3 次、尖括号截断多处、相对路径 cwd 漂移多次打错文件） | 各次 IndentationError/FileNotFound 输出 |
| D4 | 文档数字手抄漂移（测试总数 74 误记为 78、bootstrap 全精度浮点直出） | 手册生成后以 metrics.json 现算为准并由测试钉住 |

## 2. 补强前后运行时证据

| 检查 | 补强前 | 补强后（本机实测） |
|---|---|---|
| 语法检查 | 无门禁，语法断裂在跑测试时才暴露 | verify_all compile PASS（src+tests 逐文件 compile） |
| 全测试 | 数字散落在对话与 ledger | unittest discover Ran 139 OK，verify_all 内嵌复跑同口径 |
| 演示确定性 | 仅 extractor 级双跑断言 | verify_all 双跑完整 demo：facts/metrics/run_manifest 哈希一致 |
| E01 完整性 | 靠 check_a1 顺带 | 独立复验 SHA256SUMS 30/30 |
| 路由地图 | 无 | FEATURE_MAP.md（模块入口/契约/验收命令三表） |

实测输出（python3 -m e02.src.verify_all）：
compile: PASS / unittest e02: PASS (Ran 139) / demo determinism: PASS / e01 sha256sums: 30/30 / VERIFY_ALL PASS

## 3. 未覆盖边界

- WP08 两项真人输入未到位：REF-N 具名专家结论、负责人签核（正式评价 HOLD）。
- T02 本地默认：B/C 臂为本地 stub，真实模型接线未授权；T15/T16 独立标注未执行，REF-F 不存在。
- 工具层尖括号截断问题未根治：靠 verify_all 的 compile 检查兜底，不靠自觉。
- 平台：仅本机 Windows + Python 3.14 验证；bootstrap 单种子（20261212）单运行，与基线对比依赖存档 metrics.json。
- 规模：仅 cohort 80；全量 36927 商品的快照与演示未跑。
