# E02-F Demo Report (DEV_NOT_FORMAL)

Formal evaluation remains HOLD (REF-N expert review + owner signoff pending). Demo scoring compares Arm A rule facts against E01 REF-O at (product, attribute) pair level.

- snapshot_id: 84f88137ee1979bce86d1ee2570fc0d66879c142b6781c03a75a471611715aff
- ruleset: arm-a-rules-v1
- facts: 415 (partial: 172)
- gate tiers: publish 214 review 162 block 39 (gated P=0.8107 R=0.4841 F1=0.6062)
- TP=262 pred_pairs=352 gold_pairs=345
- precision=0.7443 recall=0.7594 F1=0.7518
- value-level: TP=134 P=0.3807 R=0.3884 F1=0.3845
- bootstrap CI (1000x product-cluster): P [0.698, 0.789] R [0.698, 0.818] F1 [0.710, 0.790]
- executor sealing: A facts=415 B facts=0 C facts=0 sealed_ok=True
- review queue (blind): total=217 FP=39 FN=178 (verdict/reviewer/minutes intentionally empty)

| attribute | tp | pred | gold | precision | recall |
|---|---|---|---|---|---|
| food.allergen_statement | 3 | 8 | 3 | 0.375 | 1.000 |
| food.brand | 57 | 63 | 67 | 0.905 | 0.851 |
| food.caffeine_claim | 2 | 2 | 2 | 1.000 | 1.000 |
| food.carbohydrate | 1 | 1 | 1 | 1.000 | 1.000 |
| food.carbonation | 0 | 1 | 0 | 0.000 | 0.000 |
| food.dietary_claim | 21 | 22 | 23 | 0.955 | 0.913 |
| food.energy | 1 | 1 | 1 | 1.000 | 1.000 |
| food.fat_claim | 6 | 6 | 6 | 1.000 | 1.000 |
| food.flavor | 21 | 34 | 36 | 0.618 | 0.583 |
| food.form | 7 | 16 | 17 | 0.438 | 0.412 |
| food.grain_type | 8 | 8 | 11 | 1.000 | 0.727 |
| food.ingredients | 11 | 18 | 12 | 0.611 | 0.917 |
| food.key_ingredient | 8 | 14 | 11 | 0.571 | 0.727 |
| food.lactose_claim | 0 | 0 | 1 | 0.000 | 0.000 |
| food.milk_ingredient | 0 | 0 | 4 | 0.000 | 0.000 |
| food.net_count | 4 | 7 | 10 | 0.571 | 0.400 |
| food.net_mass | 29 | 35 | 36 | 0.829 | 0.806 |
| food.oil_type | 1 | 2 | 1 | 0.500 | 1.000 |
| food.origin_country | 11 | 18 | 11 | 0.611 | 1.000 |
| food.packaging_type | 12 | 19 | 24 | 0.632 | 0.500 |
| food.preparation_method | 7 | 13 | 10 | 0.538 | 0.700 |
| food.protein | 2 | 2 | 2 | 1.000 | 1.000 |
| food.pungency | 0 | 0 | 1 | 0.000 | 0.000 |
| food.salt_content | 0 | 1 | 0 | 0.000 | 0.000 |
| food.serving_size | 1 | 1 | 1 | 1.000 | 1.000 |
| food.shelf_life | 3 | 12 | 5 | 0.250 | 0.600 |
| food.sodium | 1 | 1 | 1 | 1.000 | 1.000 |
| food.storage_conditions | 24 | 26 | 24 | 0.923 | 1.000 |
| food.sugar_claim | 6 | 6 | 7 | 1.000 | 0.857 |
| food.sweetener_type | 1 | 1 | 1 | 1.000 | 1.000 |
| food.total_fat | 0 | 0 | 2 | 0.000 | 0.000 |
| food.total_sugars | 1 | 1 | 1 | 1.000 | 1.000 |
| food.volume | 13 | 13 | 13 | 1.000 | 1.000 |

## Sample facts

| product | attribute | value | unit | status |
|---|---|---|---|---|
| 1360999954.VN | food.brand | None | None | ASSERTED |
| 1360999954.VN | food.grain_type | None | None | PARTIAL |
| 1360999954.VN | food.grain_type | None | None | PARTIAL |
| 1360999954.VN | food.net_mass | 1000 | g | ASSERTED |
| 1360999954.VN | food.origin_country | None | None | PARTIAL |
| 1360999954.VN | food.preparation_method | None | None | PARTIAL |
| 1360999954.VN | food.preparation_method | None | None | PARTIAL |
| 1360999954.VN | food.storage_conditions | None | None | PARTIAL |
| 1392788557.PH | food.brand | None | None | ASSERTED |
| 1392788557.PH | food.flavor | None | None | ASSERTED |

