"""Apply GPT REVIEW-003 required corrections to REF-N (v1 -> v2)."""
import hashlib
import json
import os
import shutil

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "reference_normative.jsonl")
BAK = os.path.join(BASE, "reference_normative_v1.jsonl")
shutil.copyfile(SRC, BAK)

ALL5 = ["beverage_non_alcoholic", "dairy", "condiment_sauce", "snack_candy", "grain_staple"]
NUTRI_BASIS = "per 100g / per 100mL / per serving / per pack as declared; retain original basis"

rows = []
with open(SRC, encoding="utf-8") as fh:
    for line in fh:
        if line.strip():
            rows.append(json.loads(line))
by_id = {r["attribute_id"]: r for r in rows}


def patch(attr_id, **kw):
    by_id[attr_id].update(kw)


patch("food.brand", definition="商品对外使用的品牌名称")
patch("food.manufacturer", definition="生产商或制造商名称（与品牌、经销商、进口商及贸易商区分）")
patch("food.net_mass", definition="以重量标示的净含量", requirement_level="conditional")
patch("food.volume", canonical_name="Net Volume", definition="以体积标示的净含量",
      applicable_product_types=ALL5, requirement_level="conditional")
patch("food.serving_size", applicable_product_types=ALL5,
      definition="每份食用量（支持数值、单位及原始份量描述）")
patch("food.ingredients", definition="商品配料表原文（不接受制作食谱所需材料）")
patch("food.energy", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="能量（支持 kJ/kcal 及不同计量基准）")
patch("food.protein", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="蛋白质含量（支持原文每份及每包装口径）")
patch("food.total_fat", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="脂肪总量（不得与饱和脂肪、反式脂肪混淆）")
patch("food.carbohydrate", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="碳水化合物总量（Total Carbohydrate 不等同 Net Carbs）")
patch("food.total_sugars", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="总糖含量（含天然糖与添加糖；糖成分名称不等于糖含量）")
patch("food.sodium", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="钠含量（钠化合物名称不等于钠含量）")
patch("food.allergen_statement", applicable_product_types=ALL5,
      definition="致敏原声明原文（区分存在声明、可能含有与不含声明）")
patch("food.storage_conditions", applicable_product_types=ALL5,
      definition="储存条件（区分未开封与开封后储存）")
patch("food.shelf_life", applicable_product_types=ALL5,
      definition="保质期限（与具体到期日期不可等同）")
patch("food.flavor", applicable_product_types=ALL5,
      definition="口味或风味描述（不得据此推断实际成分；牛奶风味等细分见 milk_flavor，不重复计分）")
patch("food.form", applicable_product_types=ALL5,
      definition="物理形态（Enum 允许值 liquid/powder/solid 等以原文为准，可扩展并登记）")
patch("food.total_weight", canonical_name="Gross Weight",
      definition="总重量（仅接受明确包含包装的重量）", applicable_product_types=ALL5)
patch("food.added_sugars", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="添加糖含量（不能从添加糖配料推算含量）")
patch("food.key_ingredient", applicable_product_types=ALL5,
      definition="原文突出宣称的关键成分（商品成分本身）")
patch("food.salt_content", applicable_product_types=ALL5, measurement_basis=NUTRI_BASIS,
      definition="食盐定量含量（食盐作为配料不等于定量含量）")
patch("food.caffeine_content", applicable_product_types=ALL5,
      measurement_basis="per 100g / per 100mL / per serving as declared",
      definition="咖啡因定量含量（声明见 caffeine_claim）")
patch("food.sugar_claim", applicable_product_types=ALL5,
      definition="糖相关声明原文（无糖/低糖/无添加糖等宣称，不证明达标；与总糖、添加糖定量事实隔离）")
patch("food.milk_fat_content", applicable_product_types=["dairy", "condiment_sauce"],
      measurement_basis="per 100g or per 100mL or percent as declared",
      definition="乳脂肪含量（支持质量百分比等原始口径；不得与总脂肪等同）")
patch("food.lactose", applicable_product_types=["dairy", "beverage_non_alcoholic"],
      definition="乳糖定量含量（无乳糖声明不能直接赋值为 0g，声明见 lactose_claim）")
patch("food.live_cultures", applicable_product_types=ALL5,
      definition="活菌声明或菌株及数量原文（区分一般益生菌宣称与明确活菌声明）")
patch("food.milk_ingredient",
      definition="含牛奶成分（配料中的乳成分证据；作为 Key Ingredient 子属性，不能由品牌词或品类名称直接推断）")
patch("food.milk_flavor",
      definition="牛奶风味宣称（作为 Flavor 子属性，不证明含牛奶成分，不与 Flavor 重复计分）")
patch("food.oil_type", applicable_product_types=ALL5,
      definition="油脂种类原文（区分商品本身的油脂类型与配料中的油脂）")
patch("food.sweetener_type", applicable_product_types=ALL5,
      definition="甜味剂种类原文（区分糖类成分与非糖甜味剂）")
patch("food.grain_type", definition="粮食种类原文（与具体品种、加工形态及糙米等加工特征区分）")
patch("food.preparation_method", applicable_product_types=ALL5,
      definition="食用/冲泡/复水/烹调方式原文（区分各情形，以原文为准）")


def new_entry(attr_id, canonical, definition, data_type, unit, basis, cats, source):
    return {
        "attribute_id": attr_id, "canonical_name": canonical,
        "definition": definition, "data_type": data_type, "unit": unit,
        "measurement_basis": basis, "applicable_product_types": cats,
        "synonyms": [], "not_equivalent_to": [],
        "requirement_level": "conditional",
        "reference_source": source, "reference_version": "expert-v1-2026-12",
    }


added = [
    new_entry("food.net_content", "Net Content",
              "商品声明的净含量（上位概念；子类 net_mass/volume/net_count 按声明形式适用，不重复计分，不跨单位换算）",
              "Text", "", "", ALL5, "GS1 GPC vocabulary"),
    new_entry("food.net_count", "Net Count",
              "数量化净含量（单件数或组合包装数量）",
              "Integer", "items", "per package as declared", ALL5,
              "SAMPLE_INFORMED expert-v1-2026-12"),
    new_entry("food.caffeine_claim", "Caffeine Claim",
              "咖啡因声明原文（如 caffeine free），不证明定量含量",
              "Text", "", "", ALL5, "SAMPLE_INFORMED expert-v1-2026-12"),
    new_entry("food.lactose_claim", "Lactose Claim",
              "乳糖声明原文（如 lactose free），不证明定量含量",
              "Text", "", "", ALL5, "SAMPLE_INFORMED expert-v1-2026-12"),
    new_entry("food.fat_claim", "Fat Claim",
              "脂肪相关声明原文（低脂/无脂/无反式脂肪等），不证明定量含量",
              "Text", "", "", ALL5, "SAMPLE_INFORMED expert-v1-2026-12"),
    new_entry("food.dietary_claim", "Dietary Claim",
              "类型化饮食声明原文（Halal/Gluten Free/Vegan 等）",
              "Text", "", "", ALL5, "SAMPLE_INFORMED expert-v1-2026-12"),
]
rows.extend(added)

with open(SRC, "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")

sha = hashlib.sha256(open(SRC, "rb").read()).hexdigest()
freeze = {
    "annotator": "executor-draft-v1",
    "expert_review": "PENDING",
    "sha256": sha,
    "entries": len(rows),
    "note": "v2 per GPT E01-GPT-REVIEW-003 required corrections; B11b expert review pending; sha binds current REF-N file",
}
with open(os.path.join(BASE, "reference_normative_freeze.json"), "w", encoding="utf-8") as fh:
    json.dump(freeze, fh, ensure_ascii=False, indent=1)
print("REF-N v2 entries:", len(rows), "sha:", sha[:16])
