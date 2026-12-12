# E02-F T21 演进影响分析报告（演示变更，非正式批准变更）

状态：DEMO_NOT_FORMAL。正式本体只读未改；本报告以内存副本演示一处定义微调的影响面，真实与合成结论分开：数据为真实 cohort80 快照，变更为合成演示变更。

- changed_attrs: food.net_mass
- closure: food.net_content, food.net_count, food.net_mass, food.total_weight, food.volume
- affected_products: 35 ['1360999954.VN', '1392788557.PH', '1403154053.SG', '1484985000.MY', '1612558717.MY', '1694390766.PH', '1871448962.MY', '1912749036.PH', '2014881260.SG', '2044205910.SG']
- channel_changed_products: 0
- incremental_equals_full: True

结论：增量重算与独立全量 oracle 等价结论以 incremental_equals_full 布尔为准（KT23）；受影响集合由直接变更属性事实与依赖闭包决定（G08 演示口径）。正式采纳须走 T20 审批事务（CAS+具名批准），本演示不构成批准。
