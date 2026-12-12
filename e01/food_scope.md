# 食品范围与边界政策（WP02）

## 目标五类（INCLUDE 候选范围）

| 键 | 类别 | 类内典型 | 类外排除例 |
|---|---|---|---|
| beverage_non_alcoholic | 非酒精饮料 | 茶、咖啡即饮、果汁、碳酸饮料、植物蛋白饮料 | 饮水机、茶具、酒精饮料（单列保留） |
| dairy | 乳制品及乳饮料 | 牛奶、酸奶、奶酪、乳饮料、炼乳 | 咖啡机、奶粉罐等器具；宠物代乳粉（宠物保留类） |
| condiment_sauce | 调味品及酱料 | 酱油、鱼露、辣椒酱、橄榄油、沙拉酱 | 包装机、封口机、餐厨器具 |
| snack_candy | 休闲食品及糖果 | 糖果、牛轧糖、饼干、坚果炒货、肉干 | 玩具糖、宠物零食（宠物保留类） |
| grain_staple | 粮食及主食类 | 大米、面条、挂面、糙米组合、燕麦 | 磨粉机、包装机 |

## 单列保留类（记录保留、不入目标、不删除）

- 酒精饮料：按 alcohol 排除组判定，frame=rule_excluded，category 记 alcohol_retained
- 宠物食品：按 pet 排除组判定，category 记 pet_retained（宠物代乳粉、犬猫粮、宠物训练零食均属此类）
- 保健食品及营养补充剂：按 supplement 排除组判定，category 记 supplement_retained（蛋白粉、维生素、功能补充剂饮品）

## 边界判定表

| 情形 | 判定 |
|---|---|
| 补充剂饮品（标题主卖点为维生素/蛋白补充） | supplement_retained |
| 普通饮料附带营养宣称（非补充剂定位） | 按所属目标类 INCLUDE 候选 |
| 茶具、咖啡机、包装机等器具 | equipment 排除，frame=rule_excluded |
| 宠物可食训练零食 | pet_retained，不入 snack_candy |
| 多口味/组合装（如 Tiger Sugar：标题并列酸奶、草莓、黑糖奶茶且描述提两种口味） | 食品身份可为 INCLUDE 候选，但 variant_unclear=true |
| Variation3 型通用规格字段藏变体结构 | variant_unclear=true，事实阶段再还原 |

## 双不确定性字段

- food_identity_uncertain：商品是否属于目标食品身份不确定（资料不足、类属争议）时为 true，与三态 UNCERTAIN 对应但独立登记
- variant_unclear：单品/多规格/组合/多口味结构不清时为 true；食品身份确定（如 Tiger Sugar 属食品）不豁免变体标记

两字段分别记录、分别审计，禁止合并为单一不确定标志。
