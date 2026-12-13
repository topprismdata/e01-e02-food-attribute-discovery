"""Generate the self-contained E02-F demo handbook (DEMO_MANUAL.html)."""
import json
import os

LT = chr(60)
GT = chr(62)


def _tag(name, inner, attrs=""):
    return LT + name + attrs + GT + inner + LT + "/" + name + GT


def _esc(x):
    s = str(x)
    return s.replace("&", "&amp;")


def _row(cells):
    return _tag("tr", "".join(_tag("td", _esc(c)) for c in cells))


def _table(headers, rows):
    head = _tag("tr", "".join(_tag("th", _esc(h)) for h in headers))
    body = "".join(_row(r) for r in rows)
    return _tag("table", head + body, ' border="1"')


def build_manual(metrics, out_path):
    gate = metrics.get("gate", {})
    boot = metrics.get("bootstrap", {})
    if boot:
        for _k in ("precision_ci", "recall_ci", "f1_ci"):
            if _k in boot:
                boot[_k] = [round(float(v), 3) if v is not None else None for v in boot[_k]]
    executor = metrics.get("executor", {})
    per_attr = metrics.get("per_attribute", {})
    attr_rows = [
        [aid, pa["tp"], pa["pred"], pa["gold"],
         "%.3f" % pa["precision"], "%.3f" % pa["recall"]]
        for aid, pa in sorted(per_attr.items())
    ]
    module_rows = [
        ["T01", "资产对账", "T01_E01_ASSET_RECONCILIATION.md", "SHA 30/30"],
        ["T02", "授权（本地默认）", "stage2_v1/manifests/rights.json", "外发未授权"],
        ["T03", "基线验证", "T03_BASELINE_VERIFICATION.md", "原型 12 测试 PASS"],
        ["T04", "核心契约", "src/contract_validator.py + contracts/fact_schema.json", "六对象契约"],
        ["T05", "快照与主体图", "src/ingest.py", "snapshot 85c4b6bd…"],
        ["T06", "本体兼容层", "src/ontology.py", "42 条 DRAFT_UNAPPROVED"],
        ["T07", "A 规则基线", "src/arm_a.py", "固定词典 arm-a-rules-v1"],
        ["T08", "B/C 适配器", "src/arms_bc.py", "预算/重试/绑定"],
        ["T09", "执行器封存", "src/run_arms.py", "三臂 SHA 封存"],
        ["Demo", "评分/门禁/统计/报告", "src/demo.py, gate.py, stats_bootstrap.py", "一键运行"],
    ]
    parts = []
    parts.append(LT + "!DOCTYPE html" + GT)
    parts.append(_tag("html", "", ' lang="zh-CN"')[:-9] + GT if False else LT + "html lang=\"zh-CN\"" + GT)
    css = ("body{font-family:sans-serif;margin:2em;line-height:1.6;color:#222}"
           "table{border-collapse:collapse;margin:1em 0}"
           "td,th{border:1px solid #999;padding:4px 8px}"
           "pre{background:#f4f4f4;padding:1em;overflow-x:auto}"
           ".warn{background:#fff3cd;border:1px solid #d9a400;padding:1em}"
           ".pipe span{background:#eef;padding:4px 8px;border:1px solid #99c}")
    parts.append(_tag("head", _tag("meta", "", ' charset="utf-8"')[:-1] + GT
                      + _tag("title", "E02-F 可演示系统手册") + _tag("style", css)))
    parts.append(LT + "body" + GT)
    parts.append(_tag("h1", "E02-F 可完整演示系统手册"))
    parts.append(_tag("div", "状态：DEV_NOT_FORMAL。正式评价 HOLD——REF-N 具名专家复核与负责人签核（WP08）未完成；本手册全部指标为演示口径，不冒充正式结果。", ' class="warn"'))
    parts.append(_tag("h2", "1. 系统架构"))
    pipe = ["源数据与 E01 cohort 80", "T05 确定性快照", "T06 本体适配（42 条草案）",
            "T07/T08/T09 三臂执行与封存", "证据门禁回验", "配对+值层评分",
            "Bootstrap 区间", "报告与运行清单"]
    parts.append(_tag("p", "管道", ' class="pipe"') + "".join(
        _tag("span", _esc(s)) + " → " for s in pipe))
    parts.append(_tag("h2", "2. 模块地图"))
    parts.append(_table(["任务", "模块", "主交付", "要点"], module_rows))
    parts.append(_tag("h2", "3. 一键运行"))
    parts.append(_tag("pre", _esc(
        "cd /d/projects\n"
        "python3 -m e02.src.ingest --csv AutoPKG/data/lazada_autopkg_product_data_file_path.csv "
        "--cohort e01/pilot_cohort_manifest.json --evidence e01/reference_observable_evidence_final.jsonl "
        "--out-dir e02/reports/snapshot_cohort80\n"
        "python3 -m e02.src.ontology\n"
        "python3 -m e02.src.demo\n"
        "python3 -m unittest discover -s e02/tests")))
    parts.append(_tag("h2", "4. 输出地图"))
    parts.append(_table(["阶段", "产物路径"], [
        ["快照", "e02/reports/snapshot_cohort80/（四 JSONL + snapshot_manifest.json）"],
        ["本体", "e02/reports/ontology_adapter_report.json"],
        ["演示", "e02/reports/demo/（facts/evidence/metrics/DEMO_REPORT.md/index.html/run_manifest.json/executor/）"],
        ["执行器独立运行", "e02/reports/executor_demo/（三臂封存）"],
    ]))
    parts.append(_tag("h2", "5. 当前演示指标"))
    _tiers = gate.get("tiers", {})
    _ev = metrics.get("evaluate_asserted", {})
    parts.append(_tag("p", "配对层 TP=%s pred=%s gold=%s P=%.4f R=%.4f F1=%.4f；"
                      "值层 TP=%s P=%.4f R=%.4f F1=%.4f；"
                      "门禁三态 PUBLISH=%s REVIEW=%s BLOCK=%s；"
                      "完整事实（ASSERTED）TP=%s pred=%s gold_units=%s P=%.4f R=%.4f F1=%.4f；"
                      "品牌词典 %s 条（sha256=%s，缺失=%s）。" % (
        metrics.get("tp"), metrics.get("pred_pairs"), metrics.get("gold_pairs"),
        metrics.get("precision", 0), metrics.get("recall", 0), metrics.get("f1", 0),
        metrics.get("value_tp"), metrics.get("value_precision", 0),
        metrics.get("value_recall", 0), metrics.get("value_f1", 0),
        _tiers.get("publish"), _tiers.get("review"), _tiers.get("block"),
        _ev.get("tp"), _ev.get("asserted_pred"), _ev.get("gold_units"),
        _ev.get("precision", 0), _ev.get("recall", 0), _ev.get("f1", 0),
        metrics.get("brand_lexicon_size"),
        (metrics.get("brand_lexicon_sha256") or "无")[:16] + ("…" if metrics.get("brand_lexicon_sha256") else ""),
        metrics.get("brand_lexicon_missing"))))
    if boot:
        parts.append(_tag("p", "Bootstrap 95%% CI（1000 次商品聚类重抽样，种子 %s）：P [%s, %s]，R [%s, %s]，F1 [%s, %s]。" % (
            boot.get("seed"), boot.get("precision_ci", [0, 0])[0], boot.get("precision_ci", [0, 0])[1],
            boot.get("recall_ci", [0, 0])[0], boot.get("recall_ci", [0, 0])[1],
            boot.get("f1_ci", [0, 0])[0], boot.get("f1_ci", [0, 0])[1])))
    parts.append(_table(["属性", "tp", "pred", "gold", "precision", "recall"], attr_rows))
    parts.append(_tag("h2", "6. 边界与已知差距"))
    for item in [
        "正式评价 HOLD：须 REF-N 具名专家结论（42 条工单）+ 负责人签核后，按 WP08 手册收口至 8/8。",
        "B/C 适配器已要求完整事实契约（主体图可见、证据绑定、T04 校验）并逐字节封存原始响应；演示提供方仍为本地 stub，真实模型接线须另行授权（T02 本地默认：真实原文不外发）。",
        "Arm A 已知弱项：net_count 精确率低、preparation_method 召回低；品牌依赖 KG 词表连接。",
        "演示评分金标为 E01 REF-O（负责人确认版），非独立 REF-F（T13–T16 未启动）。",
        "全部输出确定性可复现：同输入同快照哈希，逐件 SHA 封存可验篡改，E01 冻结字节只读。",
    ]:
        parts.append(_tag("p", "• " + _esc(item)))
    parts.append(_tag("p", "snapshot_id: " + _esc(metrics.get("snapshot_id"))))
    parts.append(LT + "/body" + GT + LT + "/html" + GT)
    page = "\n".join(parts) + "\n"
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    return out_path


def main():
    _root = __import__("pathlib").Path(__file__).resolve().parents[2]
    metrics_path = str(_root / "e02" / "reports" / "demo" / "metrics.json")
    with open(metrics_path, encoding="utf-8") as fh:
        metrics = json.load(fh)
    out_path = str(_root / "e02" / "DEMO_MANUAL.html")
    build_manual(metrics, out_path)
    print("manual written:", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
