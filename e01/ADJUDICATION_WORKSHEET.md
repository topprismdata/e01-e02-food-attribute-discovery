# 人工裁决工单（筛选门禁边界样本）

## 决策项：边界品类政策（须先定再裁决）
- 婴儿配方奶粉/儿童配方：是否计入目标乳制品 INCLUDE
- 食用油（橄榄油/烹调用油）：是否计入目标调味品类 INCLUDE
- 带健康宣称的羊奶粉等：按普通乳制品还是补充剂处理

## 一、保留集非 INCLUDE 共 22 条（人工逐条确认 INCLUDE/EXCLUDE/UNCERTAIN 并填 adjudicated_state）

| product_id | GPT判定 | 标题 | GPT理由与证据 |
|---|---|---|---|
| 8699336984.ID | UNCERTAIN | [SBY]Morinaga Chil Mil Platinum Formula Bayi Usia 6-12 Bulan 780g | 婴儿配方食品是否纳入乳制品边界待定 / Formula Bayi Usia 6-12 Bulan |
| 3723382031.PH | UNCERTAIN | Nido 5+ 2kg (5yrs and up) | 儿童配方奶粉与普通乳制品边界待定 / Nido 5+ 2kg (5yrs and up) |
| 2917332103.TH | UNCERTAIN | น้ำมันถั่วลิสง น้ำมันพืช พร้อมส่ง(金龙鱼、花生油1.8L）ขนาด 1.8ลิตร น้ำมันประกอบอาหาร น้ำ | 明确为食用油但五类是否涵盖食用油待定 / น้ำมันประกอบอาหาร |
| 3341264816.MY | UNCERTAIN | (1 Carton 6 Boxes) BIOLAC MILK - Baby Milk Increases Weight & Appetite Increases | 儿童增重奶制品与营养补充剂边界存疑 / Baby Milk Increases Weight & Appetite |
| 7532702872.ID | UNCERTAIN | (COD) Susu Kambing Etawaku Platinum pembersih paru paru original Bubuk Asli / Su | 羊奶粉带疾病缓解宣称，产品定位存疑 / Susu Kambing Etawaku Platinum |
| 8361984199.ID | UNCERTAIN | MINYAK ZAITUN AMMARA 100ML & 60ML EVO / EXTRA VIRGIN OLIVE OIL ATH THOIFAH | 橄榄油具体用途及目标品类归属待定 / EXTRA VIRGIN OLIVE OIL |
| 2972170789.MY | UNCERTAIN | Baijiaxian Tomato Sauce Squeeze Bottle Household Tomato Sauce Hand-Held Cake Sau | 无法确定销售番茄酱还是挤压容器 / Tomato Sauce Squeeze Bottle |
| 2437081099.SG | UNCERTAIN | [Ready Stock] Nestle NAN SupremePro 2 Premium Follow-on Formula (800g) Supreme P | 婴儿配方食品与普通乳制品边界待定 / Premium Follow-on Formula (800g) |
| 1405296301.VN | UNCERTAIN | [HCM]trà/bột lá chanh 5 - 30g | 柠檬叶茶及粉末用途和商品边界不明确 / trà/bột lá chanh 5 - 30g |
| 4111136849.MY | UNCERTAIN | Aptamil Kid Step 4 1.2kg | 儿童配方奶粉与普通乳制品边界待定 / Aptamil Kid Step 4 1.2kg |
| 1908167530.VN | UNCERTAIN | ✑✺✻ Kem béo thực vật ICEHOT hộp 454gr ( kem Rich lùn ) | 植物奶油不一定属于目标乳制品或饮料 / Kem béo thực vật ICEHOT hộp 454gr |
| 3679527998.PH | UNCERTAIN | Lactum for 6-12 Months Old 700g Infant Formula | 婴儿配方食品与普通乳制品边界待定 / Lactum for 6-12 Months Old 700g |
| 4730790127.MY | UNCERTAIN | Vitamax Power Coffee – Double Shot Energy Blend for Men and Women | 功能型咖啡与营养补充剂定位存疑 / Double Shot Energy Blend for Men and |
| 3763356119.MY | UNCERTAIN | Country Farm Organic Extra Virgin Olive Oil 250ml (Assorted) | 明确为食用油但目标品类归属待定 / Organic Extra Virgin Olive Oil 250ml |
| 4643885832.PH | UNCERTAIN | Taikoo first-class icing 1kg*2 bags of baking materials household sugar powder s | 烘焙糖粉属于食品原料但品类归属待定 / baking materials household sugar powder |
| 8135876818.ID | UNCERTAIN | gula pasir rose brand/gula putih/kuning hijau 1kg | 食用砂糖是否纳入目标调味品边界待定 / gula pasir rose brand/gula putih |
| 1359372890.VN | UNCERTAIN | Mắm Cá Mè Vinh Châu Đốc Thơm Ngon Chao Đường Thốt Nốt Hủ 500gr | 发酵鱼制品属于调味品还是鱼肉菜肴待定 / Mắm Cá Mè Vinh Châu Đốc |
| 3068830184.SG | UNCERTAIN | Meiji Step Formula Milk 800g x 2 Tins [Best Before Feb 2027] | 配方奶粉与普通乳制品边界待定 / Meiji Step Formula Milk 800g |
| 7845454621.ID | UNCERTAIN | INDOMILK POUCH 545 GRM | 仅有品牌和包装重量无法确定具体商品 / INDOMILK POUCH 545 GRM |
| 301102837.SG | EXCLUDE | Peeled Garlic 200G | 去皮鲜蒜属于生鲜蔬菜而非目标成品 / Peeled Garlic 200G |
| 2931132815.SG | UNCERTAIN | KNORR HOT AND SOUR SOUP MIX/ CHICKEN AND MUSHROOM / KNORR TIGER LILY AND MUSHROO | 速食汤料属于调味品还是独立汤品待定 / KNORR HOT AND SOUR SOUP MIX |
| 8021022787.ID | UNCERTAIN | PRODUK TERBARU SUSU PEDIASURE 850gr RASA VANILA EXP 2025 | 儿童营养配方粉与普通乳制品边界存疑 / SUSU PEDIASURE 850gr RASA VANILA |

## 二、筛选与GPT判定分歧共 32 条（现暂按GPT判定登记，人工复核后可改判）

| product_id | 层 | 筛选判定 | GPT判定 | 标题 |
|---|---|---|---|---|
| 8699336984.ID | llm_kept | INCLUDE | UNCERTAIN | [SBY]Morinaga Chil Mil Platinum Formula Bayi Usia 6-12 Bulan |
| 3723382031.PH | llm_kept | INCLUDE | UNCERTAIN | Nido 5+ 2kg (5yrs and up) |
| 2917332103.TH | llm_kept | INCLUDE | UNCERTAIN | น้ำมันถั่วลิสง น้ำมันพืช พร้อมส่ง(金龙鱼、花生油1.8L）ขนาด 1.8ลิตร น |
| 3341264816.MY | llm_kept | INCLUDE | UNCERTAIN | (1 Carton 6 Boxes) BIOLAC MILK - Baby Milk Increases Weight  |
| 7532702872.ID | llm_kept | INCLUDE | UNCERTAIN | (COD) Susu Kambing Etawaku Platinum pembersih paru paru orig |
| 8361984199.ID | llm_kept | INCLUDE | UNCERTAIN | MINYAK ZAITUN AMMARA 100ML & 60ML EVO / EXTRA VIRGIN OLIVE O |
| 2972170789.MY | llm_kept | INCLUDE | UNCERTAIN | Baijiaxian Tomato Sauce Squeeze Bottle Household Tomato Sauc |
| 2437081099.SG | llm_kept | INCLUDE | UNCERTAIN | [Ready Stock] Nestle NAN SupremePro 2 Premium Follow-on Form |
| 1405296301.VN | llm_kept | INCLUDE | UNCERTAIN | [HCM]trà/bột lá chanh 5 - 30g |
| 4111136849.MY | llm_kept | INCLUDE | UNCERTAIN | Aptamil Kid Step 4 1.2kg |
| 1908167530.VN | llm_kept | INCLUDE | UNCERTAIN | ✑✺✻ Kem béo thực vật ICEHOT hộp 454gr ( kem Rich lùn ) |
| 3679527998.PH | llm_kept | INCLUDE | UNCERTAIN | Lactum for 6-12 Months Old 700g Infant Formula |
| 4730790127.MY | llm_kept | INCLUDE | UNCERTAIN | Vitamax Power Coffee – Double Shot Energy Blend for Men and  |
| 3763356119.MY | llm_kept | INCLUDE | UNCERTAIN | Country Farm Organic Extra Virgin Olive Oil 250ml (Assorted) |
| 4643885832.PH | llm_kept | INCLUDE | UNCERTAIN | Taikoo first-class icing 1kg*2 bags of baking materials hous |
| 8135876818.ID | llm_kept | INCLUDE | UNCERTAIN | gula pasir rose brand/gula putih/kuning hijau 1kg |
| 1359372890.VN | llm_kept | INCLUDE | UNCERTAIN | Mắm Cá Mè Vinh Châu Đốc Thơm Ngon Chao Đường Thốt Nốt Hủ 500 |
| 3068830184.SG | llm_kept | INCLUDE | UNCERTAIN | Meiji Step Formula Milk 800g x 2 Tins [Best Before Feb 2027] |
| 7845454621.ID | llm_kept | INCLUDE | UNCERTAIN | INDOMILK POUCH 545 GRM |
| 301102837.SG | llm_kept | INCLUDE | EXCLUDE | Peeled Garlic 200G |
| 2931132815.SG | llm_kept | INCLUDE | UNCERTAIN | KNORR HOT AND SOUR SOUP MIX/ CHICKEN AND MUSHROOM / KNORR TI |
| 8021022787.ID | llm_kept | INCLUDE | UNCERTAIN | PRODUK TERBARU SUSU PEDIASURE 850gr RASA VANILA EXP 2025 |
| 2636001093.MY | llm_rejected | EXCLUDE | UNCERTAIN | SET IKHTIAR HAMIL LAZZ SUSUKAMBING ORI HQ (FREE SHAKER) |
| 4871532252.PH | llm_rejected | EXCLUDE | UNCERTAIN | Elegant Wedding Candy Box Creative Non-Folding Marriage Cele |
| 1124300323.PH | rule_excluded | EXCLUDE | INCLUDE | Glorious Blend ICED TEA LEMON (360g) — with Stevia Vitamin C |
| 4705348898.MY | rule_excluded | EXCLUDE | UNCERTAIN | ANASAA ANASHINEZ 2.0 BERRY FLAVORED DRINK (10 SACHETS) |
| 4261332012.PH | rule_excluded | EXCLUDE | UNCERTAIN | Ryx Beauty Drink Swiss Choco Blend Meal Replacement Drink/Be |
| 5188111065.PH | rule_excluded | EXCLUDE | UNCERTAIN | British Little Freddie Greek yogurt fruit paste imported bab |
| 1006322031.SG | not_hit | EXCLUDE | INCLUDE | Brothers-All-Natural Freeze-Dried - Fruit Crisps Fuji Apples |
| 2653370278.VN | not_hit | EXCLUDE | UNCERTAIN | Nước Cốt Atiso Đỏ 500g |
| 3448387608.PH | not_hit | EXCLUDE | UNCERTAIN | 2pcs Kirkland Signature Vegetable Oil 2.84L |
| 8299910255.ID | not_hit | EXCLUDE | INCLUDE | Pisang Lumer Milo Chuhasa |

口径说明：GPT 标签为 LLM 标注草稿（annotator_id=gpt-chatgpt-llm），本工单为人工确认入口；裁决后改填 audit_labels.csv 的 adjudicated_state 并重跑 gate。
