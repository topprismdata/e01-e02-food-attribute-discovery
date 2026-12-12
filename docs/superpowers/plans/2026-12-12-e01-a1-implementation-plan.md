# E01 A1 数据筛选与实验协议冻结 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在不修改原始数据的前提下，完成 E01 的 A1 阶段：数据清单与勘误形式化、食品三态筛选与负控审计、REF-N/REF-O 双层参考集冻结、A2 试点样本与评价协议冻结，产出 spec §8 的 12 项交付契约并通过 G1 复核。

**Architecture:** 纯 Python 标准库流式脚本链（csv/json/hashlib/random/statistics），每任务一个独立可测产物，任务间以落盘 JSON/JSONL/CSV 文件为接口。LLM 仅用于 WP03 筛选复核（B10a 冻结后）与 WP07 发现执行配置设计；人工标注以 CSV 输入文件接入。A2 执行不在本计划内，WP07 只冻结协议与运行器，运行须待 G1 通过。

**Tech Stack:** Python 3.14 标准库（unittest 做测试，本机无 pytest）；omp 可用模型 API（具体模型在 B10a/B10b 冻结时登记）；SHA256 文件清单做版本绑定。

**Spec:** `D:\projects\docs\superpowers\specs\2026-12-12-e01-food-attribute-discovery-design.md`

## Global Constraints

- 数据源：`D:\projects\AutoPKG` HEAD `d0f15e3eb8eb3c870e404b5582b8c2a58b38b550`；nodes blob `3e369a76237eddb72893e506481cb906d7b928b3`、edges blob `4707bfa41d61efca3c75bdee903f85445f1cb079`、product_data_url blob `cba7b367fcb0268adcf4ee5930c19ee932448ff7`、filepath blob `d62993ef92c4b426c0a686b1239382b4a87bb94b`；原始 CSV 只读，禁止改写
- 全量计数基线：商品 36,927 行、节点 133,920 行、边 565,728 行、distinct node_type 6,174；净候选 4,156（关键词命中 4,246 减规则排除 90）
- 授权登记四字段：intended_use = INTERNAL_RESEARCH、rights_status = UNVERIFIED、external_distribution = BLOCKED、commercial_use = BLOCKED；云端 LLM 外发须另核（B12）
- PROPOSED 数值以建议值执行并在对应门禁前正式冻结：五类各 16（共 80，开发 24 + 冻结评价 56）、人工抽验 400（150/100/50/100）、保留集精确率点估计不低于 95% 且 Wilson 下界不低于 90%、REF 规模量级（核心 20–30、每类专属 10–20、语义对 10–15 组）
- 参考集独立性：不得用 AutoPKG KG 建 REF；REF-O 由人工独立阅读冻结输入构建；语义等价规则先于评价定义；参考集、样本清单、评价代码登记 SHA256
- 任务分离：Schema Discovery 与 Fact Extraction 分开计分；发现证据与确证证据分开登记；AI 提案不得自动写入正式模型
- 版本管理：`D:\projects` 非 git 仓库，各任务以「验收脚本 PASS + 更新 SHA256SUMS」为检查点，不执行 git commit（建仓与否由用户另行决定）
- A2 执行（属性发现正式运行）不在本计划内；WP07 只产出运行器与冻结配置，运行须 G1 通过后另行授权

## Review Focus

- 泰语/越南语食品标题不含任何关键词：预期落入负控审计抽样框被检出漏检，而不是被静默判为非食品（WP03 测试钉住）
- highlight/specifications 为 null、images 为空列表：预期按缺失处理，不崩溃、不当作证据（WP01/WP03 测试钉住）
- 多口味/组合装变体（Tiger Sugar 型、Variation3 型）：预期同家族分组，开发/评价切分不泄漏同家族（WP05 测试钉住）
- LLM 筛选返回畸形输出或无置信结论：预期走 UNCERTAIN 与重试/弃权规则，永不自动 INCLUDE（WP03 测试钉住）
- 指标分母为零（如无合并提案时的 M04）：预期返回 NOT_APPLICABLE，不自动记 100% 或 0%（WP07 测试钉住）

## File Structure

工作目录 `D:\projects\e01\`（新建），产物与代码同仓管理：

- `manifest.py`：源码清单（HEAD/blob/文件 SHA256）与 SHA256SUMS 生成校验，约 120 行
- `dataset_audit.py`：全量一致性统计与 `node_type_frequency.csv`，含求和断言，约 150 行
- `screening.py`：规则筛选、三态判定（规则+LLM 接口）、结果 JSONL 写出，约 300 行
- `screening_audit.py`：400 分层抽样、双人标注一致性、Wilson 门禁计算，约 220 行
- `reference.py`：REF-N/REF-O schema 校验与冻结登记，约 180 行
- `cohort.py`：商品家族分组、80 样本切分与清单，约 200 行
- `evaluation.py`：M01–M08 计算（分母与弃权处理），约 200 行
- `check_a1.py`：A1 交付契约完整性验收（12 项产物存在性、哈希、门禁证据），约 150 行
- `tests/test_e01_*.py`：各任务 unittest（每任务自带）
- 产物：`source_manifest.json`、`dataset_audit.json`、`node_type_frequency.csv`、`food_scope.md`、`screening_protocol.json`、`food_screening_results.jsonl`、`screening_audit.csv`、`reference_normative.jsonl`、`reference_observable.jsonl`、`pilot_cohort_manifest.json`、`evaluation_protocol.json`、`SHA256SUMS`

---

### Task WP01: Manifest 锁定与数据审计（B01、B02）

**Files:**
- Create: `D:\projects\e01\manifest.py`
- Create: `D:\projects\e01\dataset_audit.py`
- Test: `D:\projects\e01\tests\test_e01_manifest.py`
- Produce: `D:\projects\e01\source_manifest.json`、`dataset_audit.json`、`node_type_frequency.csv`、`SHA256SUMS`

**Interfaces:**
- Consumes: `D:\projects\AutoPKG\data\` 四 CSV 与 git HEAD（只读）
- Produces: `build_manifest(repo_dir) -&gt; dict`（键：head、blobs、files{文件名: {sha256, bytes, rows}}）；`audit_nodes(rows) -&gt; dict`（键：total、distinct_types、top4_rows、mid_5_40_rows、rest_rows，内部断言三段和等于 total、类型数和等于 distinct）

- [ ] **Step 1: Write the failing test**

```python
import unittest
from e01.manifest import audit_nodes

class TestAuditNodes(unittest.TestCase):
    def test_counts_close(self):
        rows = ([{"node_type": "Product"}] * 4 + [{"node_type": "Brand"}] * 2
                + [{"node_type": "Flavor"}] + [{"node_type": "X1"}] * 3)
        out = audit_nodes(rows)
        self.assertEqual(out["total"], 10)
        self.assertEqual(out["distinct_types"], 4)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_manifest -v`
Expected: FAIL（`audit_nodes` 未定义）

- [ ] **Step 3: Write minimal implementation**

```python
def audit_nodes(rows):
    from collections import Counter
    counts = Counter(r["node_type"] for r in rows)
    items = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    total = sum(counts.values())
    assert total == len(rows)
    return {"total": total, "distinct_types": len(counts),
            "top4_rows": sum(v for k, v in items[:4]),
            "mid_5_40_rows": sum(v for k, v in items[4:40]),
            "rest_rows": sum(v for k, v in items[40:])}
```

`manifest.py` 三个函数同文件实现：`audit_nodes(rows)`（见上代码块）、`build_manifest(repo_dir)`（对四 CSV 算 SHA256 与字节数、git ls-tree 取 blob SHA、写入 `source_manifest.json`，并登记授权四字段 intended_use/rights_status/external_distribution/commercial_use 与两商品文件 images 分类计数）、`write_sha256sums()`（按 WP01 起的产物清单刷新 `SHA256SUMS`）。`dataset_audit.py` 主流程导入 `audit_nodes` 输出 `node_type_frequency.csv`，并算 110805 入边源节点写入 `dataset_audit.json`（结论字段 `node_110805_classification = "SEMANTIC_DESCRIPTION_ANOMALY_CONFIRMED"`）。

- [ ] **Step 4: Run tests and audit, verify pass**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_manifest -v && python3 -m e01.dataset_audit`
Expected: PASS；`node_type_frequency.csv` 行数 = 6,174 数据行，频数和 = 133,920（脚本内断言失败则退出非零）

- [ ] **Step 5: Checkpoint**

Run: `cd /d/projects/e01 && python3 -c "import manifest; manifest.write_sha256sums()"`
Expected: `SHA256SUMS` 含四产物行；`source_manifest.json` 中四 blob 与 Global Constraints 逐字一致

### Task WP02: 食品范围与筛选协议（B03、B05、为 B10a 定方法）

**Files:**
- Create: `D:\projects\e01\food_scope.md`
- Create: `D:\projects\e01\screening_protocol.json`
- Create: `D:\projects\e01\screening.py`（本任务仅 `validate_protocol`，WP03 扩展规则与 LLM 运行器）
- Test: `D:\projects\e01\tests\test_e01_protocol.py`
- Produce: `food_scope.md`、`screening_protocol.json`（含 B10a 待冻结字段清单，值在 WP03 Step 4 冻结，本任务只定字段与选择程序）

**Interfaces:**
- Consumes: spec §4.2 品类政策、§4.3 抽验分层；`D:\projects\autopkg_stats.py` 中 FOOD_RE 与 EXCLUDE_RE（v0 基线，记录其 SHA256 进协议）
- Produces: `validate_protocol(path) -&gt; list[str]`（返回错误列表，空列表为通过；校验五类齐备、三态枚举、多语言词表非空、输出字段齐全）；三态输出字段固定为 product_id、category、state、reason、evidence_span、food_identity_uncertain、variant_unclear

- [ ] **Step 1: Write the failing test**

```python
import json, unittest
from e01.screening import validate_protocol

class TestProtocol(unittest.TestCase):
    def test_protocol_valid(self):
        errs = validate_protocol(r"D:\projects\e01\screening_protocol.json")
        self.assertEqual(errs, [])

    def test_five_categories(self):
        p = json.load(open(r"D:\projects\e01\screening_protocol.json", encoding="utf-8"))
        self.assertEqual(len(p["target_categories"]), 5)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_protocol -v`
Expected: FAIL（文件不存在）

- [ ] **Step 3: Write food_scope.md 与 screening_protocol.json**

`food_scope.md` 固定章节：五类目标定义（非酒精饮料 / 乳制品及乳饮料 / 调味品及酱料 / 休闲食品及糖果 / 粮食及主食类，各含类内典型与类外排除例）、单列保留类（酒精饮料、宠物食品、保健食品及营养补充剂：记录保留、不入目标、不删除）、边界判定表（补充剂饮品、蛋白粉、宠物可食训练零食、茶具咖啡机等器具、Tiger Sugar 型多口味组合的 variant_unclear 标记规则）、双不确定性字段定义（food_identity_uncertain 与变体标记分开）。

`screening_protocol.json` 固定结构：target_categories（五类，键固定为 beverage_non_alcoholic / dairy / condiment_sauce / snack_candy / grain_staple 并附中文名）；keyword_lists（en/vi/th/id/ms/zh 六组；v0 基线为 autopkg_stats.py 的 FOOD_RE 词项，追加 TH 组：อาหาร、ขนม、เครื่องดื่ม、กาแฟ、ชา、นม；VI 组：đồ ăn、đồ uống、bánh kẹo、cà phê、trà sữa；ID/MS 组：makanan、minuman、kopi、teh、susu、camilan）；exclusion_lists（设备器具、宠物、酒精、补充剂四组，沿用 EXCLUDE_RE 并逐词登记）；states（INCLUDE/EXCLUDE/UNCERTAIN）；output_fields（上列七字段）；llm_b10a（model、prompt_version、temperature、batch_size、max_retries、abstain_rule 六字段，值待 WP03 冻结）；audit（seed=20261212、分层配额 150/100/50/100、双人比例下限 0.20）。

- [ ] **Step 4: Run test, verify pass**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_protocol -v`
Expected: PASS（两测试）

- [ ] **Step 5: Checkpoint**

Run: `cd /d/projects/e01 && python3 -c "import screening; print(screening.validate_protocol(r'screening_protocol.json'))"`
Expected: 输出空列表 `[]`；协议内登记 autopkg_stats.py 的 SHA256 与 WP01 的 SHA256SUMS 行对应

### Task WP03: 全量筛选与分层人工审计（B04、B11a、B10a 在占用任务内冻结）

**Files:**
- Modify: `D:\projects\e01\screening.py`（WP02 已建 validate_protocol，本任务扩展规则分类与 LLM 运行器）
- Create: `D:\projects\e01\screening_audit.py`
- Create: `D:\projects\e01\prompts\screening_v1.txt`
- Test: `D:\projects\e01\tests\test_e01_screening.py`
- Produce: `food_screening_results.jsonl`（36,927 行：frames 为 candidate/rule_excluded/not_hit）、`audit_labels.csv`（400 行模板，人工填写后为正式输入）、`screening_audit.csv`、`screening_audit_stats.json`

**Interfaces:**
- Consumes: `screening_protocol.json`（WP02）、两商品 CSV（WP01 清单锁定版本）
- Produces: `classify_rule(row, protocol) -&gt; dict`（frame 与规则层 state、reason）；`parse_llm_verdict(text) -&gt; dict`（合法三态 JSON 原样返回，畸形或缺失以下降为 UNCERTAIN 并记 reason=malformed）；`draw_audit_sample(results, seed) -&gt; dict`（四层名单：llm_kept 150、llm_rejected 100、rule_excluded 50、not_hit 100，层不足则全取）；`wilson_lower(errors, n) -&gt; float`；`precision_gate(labels) -&gt; dict`（point、wilson_lower、passed 两门槛同时判定）

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from e01.screening import parse_llm_verdict, classify_rule
from e01.screening_audit import draw_audit_sample, wilson_lower

class TestScreening(unittest.TestCase):
    def test_malformed_verdict_becomes_uncertain(self):
        out = parse_llm_verdict("not json at all")
        self.assertEqual(out["state"], "UNCERTAIN")

    def test_null_fields_do_not_crash(self):
        row = {"product_id": "1.PH", "product_name": "Rice 1kg",
               "specifications": "null", "images": "[]"}
        out = classify_rule(row, {"keyword_lists": {"en": ["rice"]},
                                  "exclusion_lists": {"equipment": ["machine"]}})
        self.assertEqual(out["frame"], "candidate")

    def test_wilson_seven_errors_of_150(self):
        w = wilson_lower(7, 150)
        self.assertTrue(w > 0.90)
        self.assertLess(w, 0.92)

    def test_not_hit_frame_is_sampled(self):
        results = ([{"product_id": f"c{i}.PH", "frame": "candidate", "state": "INCLUDE"} for i in range(200)]
                   + [{"product_id": f"n{i}.PH", "frame": "not_hit", "state": "EXCLUDE"} for i in range(150)])
        out = draw_audit_sample(results, seed=20261212)
        self.assertEqual(len(out["not_hit"]), 100)
        self.assertEqual(len(out["llm_kept"]), 150)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_screening -v`
Expected: FAIL（`parse_llm_verdict` 等未定义）

- [ ] **Step 3: Write minimal implementation**

```python
import json, math

def parse_llm_verdict(text):
    try:
        obj = json.loads(text)
    except Exception:
        return {"state": "UNCERTAIN", "reason": "malformed"}
    if obj.get("state") not in ("INCLUDE", "EXCLUDE", "UNCERTAIN"):
        return {"state": "UNCERTAIN", "reason": "malformed"}
    return obj

def wilson_lower(errors, n):
    if n == 0:
        return 0.0
    p = 1.0 - errors / n
    z = 1.95996398454
    denom = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / denom
```

`classify_rule`：标题+规格文本先查 exclusion_lists（命中记 rule_excluded 并注明组别），再查 keyword_lists（命中记 candidate），否则 not_hit；空值按 WP01 空值口径。`draw_audit_sample`：四层各自按 product_id 排序后用 `random.Random(20261212).sample` 抽取，层不足全取，输出名单与抽样概率写入模板。LLM 运行器以注入函数参数接收模型调用，单元测试用假函数，正式运行在 Step 4 冻结后接入。

- [ ] **Step 4: Freeze B10a（正式 LLM 筛选前置）**

记录可用模型（config `modelRoles` 现有 slug 与 `omp models` 输出存档），选定筛选模型；写 `prompts\screening_v1.txt`（三态判定指令 + 输出 JSON 字段与 WP02 输出字段一致 + 无法判定输出 UNCERTAIN）；把 model、prompt_version（提示词文件 SHA256 前 12 位）、temperature=0、batch_size=20、max_retries=2、abstain_rule=malformed 转 UNCERTAIN 写入 `screening_protocol.json` 的 llm_b10a。提示词调试只用候选池前 50 行，冻结后不得再改（改版须升 prompt_version 并重跑）。

Run: `cd /d/projects && python3 -c "import json; p=json.load(open(r'e01\screening_protocol.json',encoding='utf-8')); assert all(p['llm_b10a'].values()); print('B10A_FROZEN')"`
Expected: 输出 `B10A_FROZEN`

- [ ] **Step 5: Run screening and draw audit sample**

Run: `cd /d/projects && python3 -m e01.screening && python3 -m e01.screening_audit draw`
Expected: `food_screening_results.jsonl` 恰 36,927 行（candidate 帧为关键词命中且未被规则排除者，LLM 结果回写 state/reason/evidence_span）；`audit_labels.csv` 模板 400 行四层齐备，随机种子与抽样概率已登记

- [ ] **Step 6: Human annotation (external input)**

标注员填写 `audit_labels.csv`：human_state、minutes 必填，至少 80 行填 second_state，分歧行填 adjudicated_state。运行完整性校验后方可进 Step 7：

Run: `cd /d/projects && python3 -m e01.screening_audit validate-labels`
Expected: PASS（400/400 有标签、双人子集不低于 80、分歧行均有裁决列值）；缺失则输出缺失 product_id 清单并非零退出

- [ ] **Step 7: Gate computation and checkpoint**

Run: `cd /d/projects && python3 -m e01.screening_audit gate`
Expected: 写出 `screening_audit_stats.json`（保留集点估计与 Wilson 下界、四层错误率加权汇总、not_hit 漏检数、passed 布尔）。passed 为 false 时停机并报告，按 spec §4.4 重新设计规则并用新样本复验，不放宽门槛。passed 为 true 后更新 `SHA256SUMS` 并登记 human 子集与分歧裁决记录于 `screening_audit.csv`

### Task WP04: REF-N 规范参考集（B06、B07、B11b）

**Files:**
- Create: `D:\projects\e01\reference.py`
- Create: `D:\projects\e01\reference_normative.jsonl`
- Test: `D:\projects\e01\tests\test_e01_reference.py`
- Produce: `reference_normative.jsonl`（每行一条属性，字段与 spec §5.2 十二字段一致）

**Interfaces:**
- Consumes: `food_scope.md` 五类定义（WP02）；GS1/USDA/Open Food Facts 公开字段词汇（仅词汇与定义参考，不做商品身份连接）
- Produces: `validate_reference(path, kind) -&gt; list[str]`（校验十二字段齐备、attribute_id 唯一、数值型属性 unit 与 measurement_basis 非空、not_equivalent_to 对称登记）；`freeze_reference(path) -&gt; dict`（返回条数与 SHA256，登记入后续 SHA256SUMS）

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from e01.reference import validate_reference

class TestReference(unittest.TestCase):
    def test_duplicate_id_rejected(self):
        import tempfile, json, os
        row = {"attribute_id": "food.x", "canonical_name": "X",
               "definition": "d", "data_type": "Text", "unit": "",
               "measurement_basis": "", "applicable_product_types": ["beverage"],
               "synonyms": [], "not_equivalent_to": [],
               "requirement_level": "conditional",
               "reference_source": "expert", "reference_version": "v1"}
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n" + json.dumps(row) + "\n")
            path = fh.name
        errs = validate_reference(path, "normative")
        self.assertTrue(any("duplicate" in e for e in errs))
        os.unlink(path)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_reference -v`
Expected: FAIL（`validate_reference` 未定义）

- [ ] **Step 3: Write validator and freeze helper**

实现十二字段校验、attribute_id 唯一性、数值型（Decimal/Integer）必须有 unit 与 measurement_basis、not_equivalent_to 双向对称检查；`freeze_reference` 输出条数与 SHA256 并打印。

- [ ] **Step 4: Author REF-N entries（专家作业，B11b）**

共享核心属性逐条建档（目标量级 20–30，以业务语义为准不凑数）：Brand、Manufacturer、Net Content (Mass)、Volume、Serving Size、Ingredients、Energy、Protein、Total Fat、Carbohydrate、Total Sugars、Sodium、Allergen Statement、Storage Conditions、Shelf Life、Country of Origin、Flavor、Packaging Type、Form (liquid/powder/solid)。品类专属：饮料（Caffeine Content、Added Sugars Declaration、Carbonation）、乳制品（Milk Fat Content、Lactose、Live Cultures）、调味酱料（Oil Type、Salt Content、Pungency）、休闲糖果（Sweetener Type、Nut Content）、粮油主食（Grain Type、Variety、Brew/Cooking Form）。困难语义对（not_equivalent_to）：Total Sugars 对 Added Sugars、Net Content 对 Total Weight、Milk (ingredient) 对 Milk Flavor、Brand 对 Manufacturer、Volume (mL) 对 Weight (g)。每条必填 reference_source 与 reference_version；审核人按 B11b 在文件外登记表签字，结论回填 reference_version。

- [ ] **Step 5: Validate, freeze and checkpoint**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_reference -v && python3 -c "import e01.reference as r; print(r.freeze_reference(r'e01\reference_normative.jsonl'))"`
Expected: PASS；打印条数与 SHA256；重复 id 与缺 unit 的数值属性均被校验拦截

### Task WP05: 商品家族分组与试点样本冻结（B08）

**Files:**
- Create: `D:\projects\e01\cohort.py`
- Test: `D:\projects\e01\tests\test_e01_cohort.py`
- Produce: `pilot_cohort_manifest.json`（开发 24 + 冻结评价 56 的 product_id 清单、家族键、种子、实际配额与偏差记录）

**Interfaces:**
- Consumes: `food_screening_results.jsonl` 中 state=INCLUDE 且属于五类目标者（WP03），并按 product_id 回连两商品 CSV 取 has_specifications 与市场、语言覆盖字段
- Produces: `family_key(row) -&gt; str`；`group_families(rows) -&gt; dict[str, list[str]]`（家族键到 product_id 列表）；`select_cohort(results, seed=20261212) -&gt; dict`（dev/eval 清单，整家族同侧）

家族算法（确定性）：标题小写后保留字母数字 token，删容量词（ml/g/kg/oz/pack/pcs 结尾的数字 token）与单字符 token，取排序后唯一 token 前 6 个join为键并附市场码；同市场内首 token 相同者再按 token 集 Jaccard 不低于 0.8 并查集合同家族（分桶比较，禁止全量两两）。

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from e01.cohort import family_key, select_cohort

class TestCohort(unittest.TestCase):
    def test_variants_same_family(self):
        a = {"product_id": "1.PH", "product_name": "Tiger Sugar Milk Tea 350ml Strawberry"}
        b = {"product_id": "2.PH", "product_name": "Tiger Sugar Milk Tea 500ml Strawberry"}
        self.assertEqual(family_key(a), family_key(b))

    def test_family_never_split(self):
        rows = [{"product_id": "1.PH", "product_name": "Tiger Sugar Milk Tea 350ml Strawberry",
                 "category": "snack_candy", "state": "INCLUDE"},
                {"product_id": "2.PH", "product_name": "Tiger Sugar Milk Tea 500ml Strawberry",
                 "category": "snack_candy", "state": "INCLUDE"}]
        rows += [{"product_id": f"{i}.PH", "product_name": f"Unique Item{i} Product{i}",
                  "category": "snack_candy", "state": "INCLUDE"} for i in range(10, 40)]
        out = select_cohort(rows, seed=20261212)
        dev = set(out["dev"]); ev = set(out["eval"])
        same_side = (("1.PH" in dev and "2.PH" in dev)
                     or ("1.PH" in ev and "2.PH" in ev))
        self.assertTrue(same_side)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_cohort -v`
Expected: FAIL（`family_key` 未定义）

- [ ] **Step 3: Write minimal implementation**

实现 family_key 与并查集合并（分桶：同市场同首 token），`select_cohort` 按类配额（5+11、粮油 4+12）以家族为单位随机填充（种子 20261212），家族整体加入直到达到或超过目标（singletons 为主时恰达配额），实际数与偏差写入清单（每条含 product_id、category、family_key；清单另记覆盖计数：两侧 has_specifications 占比、variant_unclear 计数、市场分布、含泰语或越南语字符的商品数，字符判定为简单 Unicode 区间检查）；某类可用家族不足时记入 shortages 并停机报告，不跨类借位。

- [ ] **Step 4: Run tests and cohort selection, verify pass**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_cohort -v && python3 -m e01.cohort`
Expected: PASS；`pilot_cohort_manifest.json` 中 dev 与 eval 无家族交集（脚本内断言）、每类实际数与 PROPOSED 配额偏差已记录

- [ ] **Step 5: Checkpoint**

Run: `cd /d/projects && python3 -c "import json; m=json.load(open(r'e01\pilot_cohort_manifest.json',encoding='utf-8')); print(m['counts'], m['seed'])"`
Expected: 打印各类别实际计数与种子 20261212；清单入 SHA256SUMS

### Task WP06: REF-O 可观察参考集（B06、B11c）

**Files:**
- Modify: `D:\projects\e01\reference.py`（扩展 observable 校验）
- Create: `D:\projects\e01\reference_observable.jsonl`
- Create: `D:\projects\e01\reference_observable_freeze.json`（构建隔离记录：标注者、输入清单 SHA、输出 SHA）
- Test: `D:\projects\e01\tests\test_e01_refo.py`
- Produce: `reference_observable.jsonl`（十二字段 + evidence_product_ids + observed_spans 两附加字段）

**Interfaces:**
- Consumes: `pilot_cohort_manifest.json` 冻结的 80 商品输入（标题/描述/规格原文，WP05）；`validate_reference(path, kind, cohort_ids=None)` 扩展签名（observable 时 cohort_ids 必填）
- Produces: 扩展后的 `validate_reference`（observable 额外校验：每条至少一个 evidence_product_ids 且全部在冻结 cohort 内、observed_spans 非空、引用原文片段须真实出现在对应商品文本中）；`freeze_reference` 同 WP04 复用

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from e01.reference import validate_reference

class TestRefO(unittest.TestCase):
    def test_evidence_outside_cohort_rejected(self):
        errs = validate_reference(
            r"D:\projects\e01\tests\fixtures\refo_bad.jsonl",
            "observable", cohort_ids={"1.PH"})
        self.assertTrue(any("cohort" in e for e in errs))

    def test_missing_span_rejected(self):
        errs = validate_reference(
            r"D:\projects\e01\tests\fixtures\refo_bad.jsonl",
            "observable", cohort_ids={"9.PH"})
        self.assertTrue(any("span" in e for e in errs))
```

夹具 `tests\fixtures\refo_bad.jsonl` 在本步随测试一并写：两行，首行 evidence_product_ids=["9.PH"] 且 observed_spans 为空、次行 evidence_product_ids=["outside.PH"] 且 spans 非空。

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_refo -v`
Expected: FAIL（observable 校验未实现，错误列表为空）

- [ ] **Step 3: Extend validator**

在 WP04 校验基础上加 observable 分支：附加字段齐备性、evidence_product_ids 非空且为 cohort 子集、observed_spans 非空；原文片段真实性由构建脚本在冻结时用 cohort 输入文本做包含检查（片段须为对应商品字段子串），不通过不予冻结。

- [ ] **Step 4: Build REF-O（独立标注作业，B11c）**

标注者只读冻结 cohort 的 80 商品原文（manifest 清单内 id 的标题/描述/规格），按品类逐个登记可观察属性：每条含十二字段（值按原文语义填写，unit/basis 按原文表述登记、原文未披露则 requirement_level 记为 observed_only 并在 definition 注明来源局限）加 evidence_product_ids 与 observed_spans。标注者不得接触任何属性发现输出（本阶段尚无输出，此约束写入 freeze 记录）。实际登记范围：dev 24 与 eval 56 全部样本，条目按 canonical 属性去重、证据按商品逐条保留。

- [ ] **Step 5: Validate, freeze and checkpoint**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_refo -v && python3 -c "import json, e01.reference as r; m=json.load(open(r'e01\pilot_cohort_manifest.json',encoding='utf-8')); ids=set(m['dev']+m['eval']); print(r.validate_reference(r'e01\reference_observable.jsonl','observable',ids)); print(r.freeze_reference(r'e01\reference_observable.jsonl'))"`
Expected: PASS 且错误列表为空；打印 REF-O 条数与 SHA256；`reference_observable_freeze.json` 含标注者、输入 manifest SHA、输出 SHA 后入 SHA256SUMS

### Task WP07: 评价协议与 A2 执行配置（B09、B10b、B11d；不执行 A2）

**Files:**
- Create: `D:\projects\e01\evaluation.py`
- Create: `D:\projects\e01\discovery_runner.py`
- Create: `D:\projects\e01\prompts\discovery_v1.txt`（B10b 冻结时写）
- Test: `D:\projects\e01\tests\test_e01_evaluation.py`
- Produce: `evaluation_protocol.json`（状态字段 status=PROPOSED，含 M01–M08 公式、分母与弃权规则、基线定义、B10b 待冻结字段）

**Interfaces:**
- Consumes: `reference_observable.jsonl`、`reference_normative.jsonl`（WP04/WP06）、`pilot_cohort_manifest.json`（WP05）、`screening_audit_stats.json` 的 passed（WP03）
- Produces: `match_attribute(proposal, ref_entry) -&gt; bool`（canonical_name 小写去空格相等，或提案名在 ref synonyms 内）；`compute_metrics(proposals, ref_o, ref_n, adjudications) -&gt; dict`（每项含 value、numerator、denominator、status，status 取 OK 或 NOT_APPLICABLE）；`assert_g1_passed(stats) -&gt; None`（passed 非真值时抛 RuntimeError）；`run_discovery(products, b10b, llm_fn, g1_stats) -&gt; dict`（先过门禁断言，再逐商品调用，输出 proposals 与 failures 两表）

指标口径（与 spec §6 一致）：M01 有效提案/已裁决提案；M02 正确匹配 REF-O 数/适用 REF-O 数；M03 冗余新增/全部新增提案；M04 错误合并/全部合并或复用动作；M05 定义完整提案/需定义提案；M06 证据成立提案/需证据提案；M07 工时合计与每条工时（来自裁决记录 minutes）；M08 双 REF 之外经独立裁决有效数（D01 纪律：仅属 REF-N 者不计、回写冻结 REF-O 禁止）。未裁决提案不计入对应分母并单独计数报告。

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from e01.evaluation import compute_metrics
from e01.discovery_runner import assert_g1_passed

class TestMetrics(unittest.TestCase):
    def test_zero_denominator_not_applicable(self):
        out = compute_metrics([], [], [], {})
        self.assertEqual(out["M04"]["status"], "NOT_APPLICABLE")
        self.assertIsNone(out["M04"]["value"])

    def test_refn_only_not_counted_as_m08(self):
        ref_n = [{"canonical_name": "Caffeine Content", "synonyms": []}]
        props = [{"proposal_id": "p1", "canonical_name": "Caffeine Content",
                  "governance_action": "NEW"}]
        adj = {"p1": {"valid": True, "novel_validated": True}}
        out = compute_metrics(props, [], ref_n, adj)
        self.assertEqual(out["M08"]["numerator"], 0)

    def test_runner_refuses_without_g1(self):
        with self.assertRaises(RuntimeError):
            assert_g1_passed({"passed": False})
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_evaluation -v`
Expected: FAIL（`compute_metrics` 未定义）

- [ ] **Step 3: Write minimal implementation**

实现 match_attribute、compute_metrics（八项公式与 NOT_APPLICABLE 规则）、assert_g1_passed、run_discovery（llm_fn 注入，输出畸形计入 failures 不生成提案）。基线定义写入协议：pilot 基线为 WP02 关键词表驱动的规则抽取（仅 dev 24 运行作可行性对照），正式预注册对照实验留 G3。

- [ ] **Step 4: Assemble evaluation_protocol.json and freeze B10b procedure**

协议含：八项指标公式与分母、弃权规则、基线定义、结论边界表（spec §7 D03）、llm_b10b 六字段初始空值与冻结程序（选定发现模型、写 discovery_v1.txt、登记 model/prompt_version(SHA 前 12 位)/temperature/batch_size/budget/max_runs=2、调优仅用 dev 24）。本任务只落协议与程序，不填 B10b 值、不运行发现。

- [ ] **Step 5: Run tests and checkpoint (no A2 execution)**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_evaluation -v && python3 -c "import json; p=json.load(open(r'e01\evaluation_protocol.json',encoding='utf-8')); print(p['status'], p['llm_b10b'])"`
Expected: PASS（三测试）；协议 status=PROPOSED、B10b 字段为空；`assert_g1_passed` 在无 G1 统计时拒绝运行（测试已钉住）；本任务不产生任何发现提案文件

### Task WP08: A1 收口与 G1 复核（12 项交付契约 + 签核）

**Files:**
- Create: `D:\projects\e01\check_a1.py`
- Create: `D:\projects\e01\g1_signoff.json`（负责人签核时填写）
- Test: `D:\projects\e01\tests\test_e01_check_a1.py`
- Produce: 最终 `SHA256SUMS`（覆盖 12 项产物与签核文件）、G1 复核表（check_a1 输出）

**Interfaces:**
- Consumes: WP01–WP07 全部产物、`screening_audit_stats.json` 的 passed（WP03）
- Produces: `run_checks(base_dir, required=None) -&gt; dict`（键：checks[{name, pass, detail}]、all_pass）；命令行 `python3 -m e01.check_a1` 打印八组检查表并以 all_pass 决定退出码

检查组固定为八组：①12 项产物存在性；②SHA256SUMS 与实文件哈希一致；③数据审计数（节点总数 133,920、distinct 类型 6,174、频数和断言）；④筛选结果 36,927 行与审计门禁 passed；⑤REF-N/REF-O 校验通过且 REF-O 证据在 cohort 内；⑥cohort 开发/评价 id 与家族键零交集；⑦协议字段：llm_b10a 非空、evaluation_protocol 的 status 已登记；⑧g1_signoff.json 条件（签核人、决定=APPROVED、两协议 SHA 与当前文件一致）。

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from e01.check_a1 import run_checks

class TestCheckA1(unittest.TestCase):
    def test_missing_artifact_named(self):
        out = run_checks(r"D:\projects\e01", required=["does_not_exist.json"])
        self.assertFalse(out["all_pass"])
        self.assertTrue(any("does_not_exist.json" in c["detail"] for c in out["checks"]
                            if not c["pass"]))

    def test_sha_mismatch_detected(self):
        out = run_checks(r"D:\projects\e01", required=["screening_protocol.json"])
        names = [c["name"] for c in out["checks"]]
        self.assertIn("sha256sums_match", names)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /d/projects && python3 -m unittest e01.tests.test_e01_check_a1 -v`
Expected: FAIL（`run_checks` 未定义）

- [ ] **Step 3: Write check_a1.py**

按八组检查实现（复用 WP01 manifest 哈希、WP04/WP06 reference 校验、WP05 cohort 家族键、WP03 audit stats 读取）；缺文件统一记 FAIL 明细不抛异常；汇总打印每项 PASS/FAIL 与总数，all_pass 为真退出 0 否则退出 1。

- [ ] **Step 4: Full test suite pass**

Run: `cd /d/projects && python3 -m unittest discover -s e01/tests -v`
Expected: 全部 PASS（WP01–WP08 测试文件齐备，无 skip）

- [ ] **Step 5: Owner sign-off (external gate)**

负责人在 `g1_signoff.json` 填写 approver、decision=APPROVED、frozen_numbers（pilot_total=80、dev=24、eval=56、audit_total=400、precision_min=0.95、wilson_min=0.90，两协议当前 SHA256）。签核后任一协议文件变更使 SHA 不符、G1 自动失效须重签。未签核前运行 check_a1 预期：仅第 ⑧ 组 FAIL，其余组 PASS（此状态为正常中间态，记录在案）。

- [ ] **Step 6: Final checkpoint and G1 verdict**

Run: `cd /d/projects && python3 -c "import e01.manifest as m; m.write_sha256sums()" && python3 -m e01.check_a1`
Expected: 输出 ALL_PASS（八组全绿）并打印 G1 表：G1a 数据一致性 PASS_WITH_EVIDENCE、G1b 筛选与审核 PASS_WITH_EVIDENCE、G1c 参考集冻结 PASS_WITH_EVIDENCE、G1d 样本与协议冻结 PASS_WITH_EVIDENCE。A2 仍为 HOLD：B10b 冻结与 A2 执行授权是独立后续步骤，本计划不自动放行。
