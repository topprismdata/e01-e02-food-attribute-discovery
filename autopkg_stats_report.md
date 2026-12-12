# AutoPKG 全量统计报告

- 仓库: D:\projects\AutoPKG
- HEAD: d0f15e3eb8eb3c870e404b5582b8c2a58b38b550
- 口径: 空值 = 空字符串 / null / 空列表（不分大小写）；市场 = product_id 尾缀（`数字.两位码`）；脚本桶 = 按 Unicode 区间层级判定（thai/hangul/kana/han 出现即归类，vietnamese_latin 需至少 2 个预组合字符，其余 latin/cyrillic/arabic）（代理指标，非语种识别）

## Blob SHA 与 ChatGPT 审计值对照

| 文件 | 实际 blob SHA | 一致 |
|---|---|---|
| lazada_autopkg_kg_edges.csv | 4707bfa41d61efca3c75bdee903f85445f1cb079 | YES |
| lazada_autopkg_kg_nodes.csv | 3e369a76237eddb72893e506481cb906d7b928b3 | YES |
| lazada_autopkg_product_data_url.csv | cba7b367fcb0268adcf4ee5930c19ee932448ff7 | YES |

## 商品文件 products_url

- 行数: 36927；distinct product_id: 36927；重复出现 id 数: 0；重复多余行: 0；非标准 id 行数: 0
- images 分类: 含 URL 0；本地文件名 36005；空 922
- 食品饮料关键词候选（标题+规格）: 4246；其中设备/宠物类已排除 90；净候选 4156

市场分布（按行）：

| 市场 | 行数 | 占比 |
|---|---|---|
| PH | 8984 | 24.3% |
| ID | 8068 | 21.8% |
| SG | 7053 | 19.1% |
| VN | 5788 | 15.7% |
| MY | 4370 | 11.8% |
| TH | 2664 | 7.2% |

字段非空率：

| 字段 | 非空行数 | 非空率 |
|---|---|---|
| product_id | 36927 | 100.0% |
| product_name | 36927 | 100.0% |
| highlight | 11906 | 32.2% |
| description | 29626 | 80.2% |
| specifications | 21365 | 57.9% |
| images | 36005 | 97.5% |
| description_images | 2760 | 7.5% |

主导脚本桶（每行取一种）：

| 脚本桶 | 行数 | 占比 |
|---|---|---|
| latin | 28295 | 76.6% |
| vietnamese_latin | 5285 | 14.3% |
| thai | 2656 | 7.2% |
| han | 636 | 1.7% |
| kana | 44 | 0.1% |
| hangul | 11 | 0.0% |

食品饮料候选样本（前 15）：

- 479512.PH | First Vitaplus Lady Fingers Tea Box of 20 Sachets (Okra)
- 131490596.PH | Christmas Wooden Message Blackboard Decoration DIY \"Price Tickets about 24 Leng
- 159130796.PH | Wei bian Christmas 15cm Blue-Green Christmas Decoration Gradient Christmas Tree 
- 599888713.PH | 4 IN 1 PERFECT PANCAKE MAKER
- 737118328.PH | WanWan Choco chip milktea powder
- 1186616307.PH | KITTENS MILK: JUMBO 500g Beaphar Lactol Milk Replacer for Kittens FOR KITTENS AN
- 1263082081.PH | Bertolli Organic Extra Light Taste Olive Oil 1.5 L
- 1378270578.PH | Campbells Homestyle Country-Style Beef Noodle Soup 10.5oz Set of 4
- 1514146659.PH | Starbucks Signature Premium Chocolate Drink 275mL
- 1694390766.PH | EMBORG Greek Style Cheese in oil w/Herbs & Spices 300g
- 1825994687.PH | ☀LLC☀[Canada Recommended] Honlife Cereal Yogurt Fruit Granola 300g
- 1887877599.PH | Tiger Sugar Yogurt Strawberry Brown Sugar Milk Tea 350ml
- 297608809.PH | RuYiYu - 60x60x55CM/L W H  Special Simple Foldable Square Dining Table  Snack Ta
- 597026741.PH | VL Tuna Skin Pop Keto Snack 50 g
- 763286796.PH | Multifunction Electric Automatic Nut Feeding Bread Maker Toaster Toast Cake Baki

## 商品文件 products_filepath

- 行数: 36927；distinct product_id: 36927；重复出现 id 数: 0；重复多余行: 0；非标准 id 行数: 0
- images 分类: 含 URL 36801；本地文件名 69；空 57
- 食品饮料关键词候选（标题+规格）: 4246；其中设备/宠物类已排除 90；净候选 4156

市场分布（按行）：

| 市场 | 行数 | 占比 |
|---|---|---|
| PH | 8984 | 24.3% |
| ID | 8068 | 21.8% |
| SG | 7053 | 19.1% |
| VN | 5788 | 15.7% |
| MY | 4370 | 11.8% |
| TH | 2664 | 7.2% |

字段非空率：

| 字段 | 非空行数 | 非空率 |
|---|---|---|
| product_id | 36927 | 100.0% |
| product_name | 36927 | 100.0% |
| highlight | 11906 | 32.2% |
| description | 29626 | 80.2% |
| specifications | 21365 | 57.9% |
| images | 36870 | 99.8% |
| description_images | 24665 | 66.8% |

主导脚本桶（每行取一种）：

| 脚本桶 | 行数 | 占比 |
|---|---|---|
| latin | 28295 | 76.6% |
| vietnamese_latin | 5285 | 14.3% |
| thai | 2656 | 7.2% |
| han | 636 | 1.7% |
| kana | 44 | 0.1% |
| hangul | 11 | 0.0% |

食品饮料候选样本（前 15）：

- 479512.PH | First Vitaplus Lady Fingers Tea Box of 20 Sachets (Okra)
- 131490596.PH | Christmas Wooden Message Blackboard Decoration DIY \"Price Tickets about 24 Leng
- 159130796.PH | Wei bian Christmas 15cm Blue-Green Christmas Decoration Gradient Christmas Tree 
- 599888713.PH | 4 IN 1 PERFECT PANCAKE MAKER
- 737118328.PH | WanWan Choco chip milktea powder
- 1186616307.PH | KITTENS MILK: JUMBO 500g Beaphar Lactol Milk Replacer for Kittens FOR KITTENS AN
- 1263082081.PH | Bertolli Organic Extra Light Taste Olive Oil 1.5 L
- 1378270578.PH | Campbells Homestyle Country-Style Beef Noodle Soup 10.5oz Set of 4
- 1514146659.PH | Starbucks Signature Premium Chocolate Drink 275mL
- 1694390766.PH | EMBORG Greek Style Cheese in oil w/Herbs & Spices 300g
- 1825994687.PH | ☀LLC☀[Canada Recommended] Honlife Cereal Yogurt Fruit Granola 300g
- 1887877599.PH | Tiger Sugar Yogurt Strawberry Brown Sugar Milk Tea 350ml
- 297608809.PH | RuYiYu - 60x60x55CM/L W H  Special Simple Foldable Square Dining Table  Snack Ta
- 597026741.PH | VL Tuna Skin Pop Keto Snack 50 g
- 763286796.PH | Multifunction Electric Automatic Nut Feeding Bread Maker Toaster Toast Cake Baki

## KG 节点

- 行数: 133920；distinct node_id: 133920；重复 id 数: 0；重复多余行: 0
- (node_type,node_name) 重复组合数: 0；多余行: 0；同一 node_name 出现在多个 node_type 下的个数: 5420
- Product 节点 distinct 名称: 36927；Product 节点名不符合 id 模式的个数: 0；distinct node_type 总数: 6174

node_type 分布（全部行，前 40 类）：

| node_type | 行数 | 占比 |
|---|---|---|
| Product | 36927 | 27.6% |
| Product Type | 16733 | 12.5% |
| Attribute Key | 15964 | 11.9% |
| Brand | 12985 | 9.7% |
| Compatibility | 4319 | 3.2% |
| Overall Dimensions | 2447 | 1.8% |
| Dimension (Length X Width X Height) | 1734 | 1.3% |
| Color | 1500 | 1.1% |
| Material | 1405 | 1.0% |
| Type | 890 | 0.7% |
| Weight Unit Options | 721 | 0.5% |
| Flavor | 691 | 0.5% |
| Title | 610 | 0.5% |
| Ingredients | 554 | 0.4% |
| Capacity | 534 | 0.4% |
| Length (Extended) | 496 | 0.4% |
| Application | 493 | 0.4% |
| Subject | 457 | 0.3% |
| Key Ingredient | 373 | 0.3% |
| Author | 355 | 0.3% |
| Model Number | 343 | 0.3% |
| Intended Location | 330 | 0.2% |
| Active Ingredient | 317 | 0.2% |
| Benefits | 314 | 0.2% |
| Special Feature | 303 | 0.2% |
| Shade Name | 289 | 0.2% |
| Profile | 257 | 0.2% |
| Diameter | 250 | 0.2% |
| Key Nutrients | 247 | 0.2% |
| Height | 242 | 0.2% |
| Age Range | 225 | 0.2% |
| Finish Type | 223 | 0.2% |
| Surface Texture | 210 | 0.2% |
| Included Components | 207 | 0.2% |
| Scented / Unscented | 206 | 0.2% |
| Design Type | 201 | 0.2% |
| Mounting Type | 184 | 0.1% |
| Dimensions (Width) | 183 | 0.1% |
| Variety | 183 | 0.1% |
| Function | 180 | 0.1% |
| (其余 6134 类) | 28838 | 21.5% |

Product 节点名市场尾缀分布（按行）：

| 市场 | 行数 | 占比 |
|---|---|---|
| PH | 8984 | 24.3% |
| ID | 8068 | 21.8% |
| SG | 7053 | 19.1% |
| VN | 5788 | 15.7% |
| MY | 4370 | 11.8% |
| TH | 2664 | 7.2% |

节点字段非空率：

| 字段 | 非空行数 | 非空率 |
|---|---|---|
| node_id | 133920 | 100.0% |
| node_type | 133920 | 100.0% |
| node_name | 133876 | 100.0% |
| description | 133920 | 100.0% |
| examples | 15964 | 11.9% |
| synonyms | 23449 | 17.5% |
| created_at | 133920 | 100.0% |
| updated_at | 133920 | 100.0% |
| ds | 133920 | 100.0% |
| model_name | 133920 | 100.0% |

审计关注节点 110805：

- node_type: Brand；node_name: B.K-motor
- description: The manufacturer, developer, or creator of a digital audio product or media asset; used to identify the source and origin of sound libraries, samples, or audio content.
- 指向 110805 的边样本（source）: ['51151', '16712']
- 110805 发出的边样本（target）: []

## KG 边

- 行数: 565728；distinct (source,target,edge_type): 565728；重复多余行: 0；自环行数: 0
- 空 source 行数: 0；空 target 行数: 0；端点不在节点集的行：source 孤儿 0，target 孤儿 0，任一端孤儿 0
- 孤立节点（从未作为端点）: 2；仅作 source: 46604；仅作 target: 74126；有任意边的节点: 133918；边端点 id 不在节点集的 distinct 数: 0

edge_type 分布：

| edge_type | 行数 | 占比 |
|---|---|---|
| has_attribute | 246995 | 43.7% |
| has_key | 217455 | 38.4% |
| has_value | 64563 | 11.4% |
| of_type | 36715 | 6.5% |

ds 分布（前 10）：

| ds | 行数 | 占比 |
|---|---|---|
| 20251230 | 565728 | 100.0% |

## 跨文件对照

- 两商品文件行数: url 36927，filepath 36927
- distinct product_id: url 36927，filepath 36927，交集 36927，仅 url 0，仅 filepath 0
- 交集上 images 字段字符串全等: 79；不同: 36848
- 商品 id 并集: 36927；KG 中 Product 节点 distinct 名称: 36927；重叠: 36927；商品不在 KG: 0；KG 商品名不在商品文件: 0

## 与 ChatGPT 审计样本结论对照（全量复核）

- url 文件 images 含 URL 的行数（全量）: 0（审计 300 条样本为 0）
- url 文件市场尾缀全集: ['ID', 'MY', 'PH', 'SG', 'TH', 'VN']（审计样本见六种尾缀）
- distinct node_type（全量）: 6174（README 称三类，节点表上方可见三类之外的类型）
- edge_type=has_attribute 行数（全量）: 246995

## 口径与 caveats

- 脚本桶是占优 Unicode 区间代理，不是语种识别；混合文本每行只归一类；vietnamese_latin 只数预组合字符，分解形式会低估
- 食品饮料候选为关键词法下限：泰/日/韩食品词覆盖稀疏，个别短词可能误检，设备/宠物排除表不完备；候选不等于可信食品子集
- 市场按 product_id 尾缀计，未独立核验实际销售市场（与审计同口径）
- 重复属性口径：node_id 重复、(node_type,node_name) 组合重复、同名跨类型；未做语义近义合并
- 图片只按字段文本分类，未验证文件存在或 URL 可达
- 抽样说明：本报告为全量流式统计，无抽样误差项；语言分布以脚本桶代理，见上
