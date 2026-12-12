"""AutoPKG full statistics (section 9 of ChatGPT audit).

Streaming stdlib-csv pass over the four data CSVs. Writes:
  D:/projects/autopkg_stats.json
  D:/projects/autopkg_stats_report.md
"""
import csv
import json
import re
import subprocess
import sys
from collections import Counter

csv.field_size_limit(sys.maxsize)
REPO = r"D:\projects\AutoPKG"
DATA = REPO + r"\data"
OUT_JSON = r"D:\projects\autopkg_stats.json"
OUT_MD = r"D:\projects\autopkg_stats_report.md"

EMPTY = {"", "null", "[]"}
def is_empty(v):
    return v is None or v.strip().lower() in EMPTY

PID_RE = re.compile(r"^\d+\.([A-Z]{2})$")

SCRIPT_PATTERNS = {
    "thai": re.compile(r"[̀-๿]"),
    "han": re.compile(r"[一-鿿]"),
    "kana": re.compile(r"[぀-ヿ]"),
    "hangul": re.compile(r"[가-힯]"),
    "vietnamese_latin": re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯạ-ỹ]"),
    "cyrillic": re.compile(r"[Ѐ-ӿ]"),
    "arabic": re.compile(r"[؀-ۿ]"),
    "latin": re.compile(r"[A-Za-z]"),
}
SCRIPT_PATTERNS["vietnamese_latin"] = re.compile(r"[À-ưạ-ỹ]")

FOOD_RE = re.compile(
    r"coffee|kopi|cà phê|ca phe|tea\b|trà|teh|chá|ชา|กาแฟ|咖啡|奶茶|饮料|"
    r"snack|makanan|minuman|bánh|kẹo|candy|chocolate|coklat|sô-cô-la|"
    r"milk|sữa|susu|นม|牛奶|奶粉|beverage|nước uống|rice|gạo|beras|ข้าว|糙米|大米|"
    r"noodle|mì|phở|bún|miến|挂面|面条|sauce|sốt|酱油|fish sauce|nước mắm|tương|"
    r"honey|mật ong|madu|蜂蜜|olive oil|dầu ăn|"
    r"cake|biscuit|cookie|面包|饼干|糕点|nougat|牛轧糖|糖果|"
    r"yogurt|sữa chua|酸奶|trà sữa|milk tea|"
    r"peanut|đậu phộng|lạc|almond|hạnh nhân|hạt điều|nuts\b|"
    r"spice|gia vị|seasoning|muối|salt|bột mì|flour|"
    r"dried fruit|trái cây sấy|mứt|jam\b|"
    r"pork|beef|chicken|thịt heo|thịt bò|thịt gà|猪肉|牛肉|鸡肉|"
    r"shrimp|tôm|squid|mực|鱼干|虾干|"
    r"beer|wine|rượu|bia|啤酒|"
    r"cheese|phô mai|奶酪",
    re.IGNORECASE,
)
EXCLUDE_RE = re.compile(
    r"coffee machine|coffee maker|máy pha cà phê|咖啡机|espresso machine|"
    r"tea pot|teapot|ấm trà|茶具|kettle|ấm đun|"
    r"packaging machine|máy đóng gói|máy hút chân không|máy xay|meat grinder|"
    r"pet food|dog food|cat food|thức ăn chó|thức ăn mèo|宠物食品|宠物粮|"
    r"fish tank|bể cá|aquarium",
    re.IGNORECASE,
)

def progress(name, n):
    if n % 200000 == 0 and n > 0:
        print(f"... {name}: {n} rows", flush=True)

def product_stats(path):
    st = {
        "file": path.split("\\")[-1],
        "rows": 0,
        "nonempty": Counter(),
        "markets": Counter(),
        "nonstandard_id": 0,
        "id_counts": Counter(),
        "images_url": 0, "images_local": 0, "images_empty": 0,
        "scripts": Counter(),
        "food_candidates": 0,
        "food_candidates_excl_equipment": 0,
        "food_excluded_equipment": 0,
        "food_samples": [],
        "images_by_id": {},
    }
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        r = csv.DictReader(fh)
        cols = r.fieldnames
        st["columns"] = cols
        for row in r:
            st["rows"] += 1
            progress(st["file"], st["rows"])
            for c in cols:
                if not is_empty(row.get(c, "")):
                    st["nonempty"][c] += 1
            pid = (row.get("product_id") or "").strip()
            st["id_counts"][pid] += 1
            m = PID_RE.match(pid)
            if m:
                st["markets"][m.group(1)] += 1
            elif pid:
                st["nonstandard_id"] += 1
            img = (row.get("images") or "").strip()
            if is_empty(img):
                st["images_empty"] += 1
            elif "http" in img.lower():
                st["images_url"] += 1
            else:
                st["images_local"] += 1
            if pid:
                st["images_by_id"][pid] = img
            text = " ".join(row.get(c) or "" for c in ("product_name", "description", "specifications", "highlight"))
            counts = {name: len(pat.findall(text)) for name, pat in SCRIPT_PATTERNS.items()}
            if counts["thai"] >= 1:
                bucket = "thai"
            elif counts["hangul"] >= 1:
                bucket = "hangul"
            elif counts["kana"] >= 1:
                bucket = "kana"
            elif counts["han"] >= 1:
                bucket = "han"
            elif counts["vietnamese_latin"] >= 2:
                bucket = "vietnamese_latin"
            elif counts["cyrillic"] >= 1:
                bucket = "cyrillic"
            elif counts["arabic"] >= 1:
                bucket = "arabic"
            elif counts["latin"] >= 1:
                bucket = "latin"
            else:
                bucket = "empty_or_other"
            st["scripts"][bucket] += 1
            hay = ((row.get("product_name") or "") + " " + (row.get("specifications") or ""))
            if FOOD_RE.search(hay):
                st["food_candidates"] += 1
                if EXCLUDE_RE.search(hay):
                    st["food_excluded_equipment"] += 1
                else:
                    st["food_candidates_excl_equipment"] += 1
                    if 15 > len(st["food_samples"]):
                        st["food_samples"].append(pid + " | " + (row.get("product_name") or "")[:80])
    st["distinct_ids"] = sum(1 for k in st["id_counts"] if k)
    st["ids_appearing_multiple"] = sum(1 for k, v in st["id_counts"].items() if k and v > 1)
    st["duplicate_id_rows"] = sum(v - 1 for k, v in st["id_counts"].items() if k and v > 1)
    return st


def node_stats(path):
    st = {"file": path.split("\\")[-1], "rows": 0, "id_counts": Counter(),
          "type_counts": Counter(), "nonempty": Counter(),
          "product_node_markets": Counter(), "product_nodes_nonstandard_name": 0,
          "target_110805": None, "product_node_names": set()}
    pair_counts = Counter()
    name_type = {}
    multi = set()
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        r = csv.DictReader(fh)
        st["columns"] = r.fieldnames
        for row in r:
            st["rows"] += 1
            progress(st["file"], st["rows"])
            for c in r.fieldnames:
                if not is_empty(row.get(c, "")):
                    st["nonempty"][c] += 1
            nid = (row.get("node_id") or "").strip()
            ntype = (row.get("node_type") or "").strip()
            nname = (row.get("node_name") or "").strip()
            if nid:
                st["id_counts"][nid] += 1
            st["type_counts"][ntype] += 1
            pair_counts[(ntype, nname)] += 1
            if nname in name_type and name_type[nname] != ntype:
                multi.add(nname)
            elif nname not in name_type:
                name_type[nname] = ntype
            if ntype == "Product":
                m = PID_RE.match(nname)
                if m:
                    st["product_node_markets"][m.group(1)] += 1
                    st["product_node_names"].add(nname)
                else:
                    st["product_nodes_nonstandard_name"] += 1
            if nid == "110805":
                st["target_110805"] = {k: (v[:200] if v else v) for k, v in row.items()}
    st["distinct_ids"] = sum(1 for k in st["id_counts"] if k)
    st["ids_appearing_multiple"] = sum(1 for k, v in st["id_counts"].items() if k and v > 1)
    st["duplicate_id_rows"] = sum(v - 1 for k, v in st["id_counts"].items() if k and v > 1)
    st["type_name_dup_pairs"] = sum(1 for v in pair_counts.values() if v > 1)
    st["type_name_dup_extra_rows"] = sum(v - 1 for v in pair_counts.values() if v > 1)
    st["names_multi_type"] = len(multi)
    return st


import os


def edge_stats(path, node_ids):
    st = {"file": path.split("\\")[-1], "rows": 0, "type_counts": Counter(),
          "ds_counts": Counter(), "src_orphan": 0, "dst_orphan": 0, "either_orphan": 0,
          "empty_src": 0, "empty_dst": 0, "self_loops": 0,
          "to_110805_sources": [], "from_110805_targets": []}
    seen = set()
    src_set = set()
    dst_set = set()
    with open(path, encoding="utf-8", errors="replace", newline="") as fh:
        r = csv.DictReader(fh)
        st["columns"] = r.fieldnames
        for row in r:
            st["rows"] += 1
            progress(st["file"], st["rows"])
            s = (row.get("source_node_id") or "").strip()
            t = (row.get("target_node_id") or "").strip()
            et = (row.get("edge_type") or "").strip()
            st["type_counts"][et] += 1
            st["ds_counts"][(row.get("ds") or "").strip()] += 1
            seen.add((s, t, et))
            if s:
                src_set.add(s)
            else:
                st["empty_src"] += 1
            if t:
                dst_set.add(t)
            else:
                st["empty_dst"] += 1
            so = bool(s) and s not in node_ids
            do = bool(t) and t not in node_ids
            if so:
                st["src_orphan"] += 1
            if do:
                st["dst_orphan"] += 1
            if so or do:
                st["either_orphan"] += 1
            if s and s == t:
                st["self_loops"] += 1
            if t == "110805" and 10 > len(st["to_110805_sources"]):
                st["to_110805_sources"].append(s)
            if s == "110805" and 10 > len(st["from_110805_targets"]):
                st["from_110805_targets"].append(t)
    st["distinct_edges"] = len(seen)
    st["duplicate_edge_rows"] = st["rows"] - len(seen)
    return st, src_set, dst_set


def git_out(args):
    return subprocess.run(["git"] + args, cwd=REPO, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout.strip()


def clean(st, heavy):
    for h in heavy:
        st.pop(h, None)
    for k in list(st.keys()):
        if isinstance(st[k], Counter):
            st[k] = dict(st[k])
    return st


def main():
    res = {"repo": REPO, "head": git_out(["rev-parse", "HEAD"])}
    blobs = {}
    for line in git_out(["ls-tree", "HEAD", "--", "data/"]).splitlines():
        meta, path = line.split("\t", 1)
        blobs[path.split("/")[-1]] = meta.split()[2]
    audit = {
        "lazada_autopkg_kg_nodes.csv": "3e369a76237eddb72893e506481cb906d7b928b3",
        "lazada_autopkg_kg_edges.csv": "4707bfa41d61efca3c75bdee903f85445f1cb079",
        "lazada_autopkg_product_data_url.csv": "cba7b367fcb0268adcf4ee5930c19ee932448ff7",
    }
    res["blob_check"] = {fn: {"actual": blobs.get(fn), "audit_expected": exp,
                              "match": blobs.get(fn) == exp} for fn, exp in audit.items()}
    url = product_stats(os.path.join(DATA, "lazada_autopkg_product_data_url.csv"))
    fp = product_stats(os.path.join(DATA, "lazada_autopkg_product_data_file_path.csv"))
    url_ids = set(url["id_counts"]) - {""}
    fp_ids = set(fp["id_counts"]) - {""}
    inter = url_ids & fp_ids
    img_eq = sum(1 for pid in inter
                 if url["images_by_id"].get(pid) == fp["images_by_id"].get(pid))
    res["product_file_cross"] = {
        "url_rows": url["rows"], "filepath_rows": fp["rows"],
        "url_distinct_ids": len(url_ids), "filepath_distinct_ids": len(fp_ids),
        "intersection": len(inter), "only_in_url": len(url_ids - fp_ids),
        "only_in_filepath": len(fp_ids - url_ids),
        "images_equal_on_intersection": img_eq,
        "images_differ_on_intersection": len(inter) - img_eq}
    nodes = node_stats(os.path.join(DATA, "lazada_autopkg_kg_nodes.csv"))
    node_ids = set(nodes["id_counts"]) - {""}
    edges, src_set, dst_set = edge_stats(os.path.join(DATA, "lazada_autopkg_kg_edges.csv"), node_ids)
    prod_ids = url_ids | fp_ids
    kg_names = nodes["product_node_names"]
    res["kg_product_overlap"] = {
        "product_ids_union": len(prod_ids), "kg_product_node_distinct_names": len(kg_names),
        "overlap": len(prod_ids & kg_names), "products_not_in_kg": len(prod_ids - kg_names),
        "kg_product_names_not_in_products": len(kg_names - prod_ids)}
    nodes["product_node_distinct_names"] = len(kg_names)
    res["edges_isolation"] = {
        "isolated_nodes": len(node_ids - src_set - dst_set),
        "source_only_nodes": len((node_ids & src_set) - dst_set),
        "target_only_nodes": len((node_ids & dst_set) - src_set),
        "nodes_with_any_edge": len(node_ids & (src_set | dst_set)),
        "endpoint_ids_not_in_nodes": len((src_set | dst_set) - node_ids)}
    clean(url, ["id_counts", "images_by_id"])
    clean(fp, ["id_counts", "images_by_id"])
    clean(nodes, ["id_counts", "product_node_names"])
    clean(edges, [])
    res["products_url"] = url
    res["products_filepath"] = fp
    res["nodes"] = nodes
    res["edges"] = edges
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(build_report(res))
    print("HEAD", res["head"])
    print("blob match", {k: v["match"] for k, v in res["blob_check"].items()})
    print("product cross", res["product_file_cross"])
    print("kg overlap", res["kg_product_overlap"])
    print("isolation", res["edges_isolation"])
    print("nodes rows/distinct/types", nodes["rows"], nodes["distinct_ids"], len(nodes["type_counts"]))
    print("edges rows/distinct/dup", edges["rows"], edges["distinct_edges"], edges["duplicate_edge_rows"])
    print("wrote", OUT_JSON, "and", OUT_MD)


def pct(n, d):
    return f"{100.0 * n / d:.1f}%" if d else "-"


def counter_lines(counter, top):
    items = sorted(counter.items(), key=lambda kv: kv[1], reverse=True)
    total = sum(counter.values())
    lines = []
    for k, v in items[:top]:
        lines.append(f"| {k} | {v} | {pct(v, total)} |")
    rest = items[top:]
    if rest:
        lines.append(f"| (其余 {len(rest)} 类) | {sum(v for k, v in rest)} | {pct(sum(v for k, v in rest), total)} |")
    return lines


def build_report(res):
    L = []
    L.append("# AutoPKG 全量统计报告")
    L.append("")
    L.append(f"- 仓库: {res['repo']}")
    L.append(f"- HEAD: {res['head']}")
    L.append("- 口径: 空值 = 空字符串 / null / 空列表（不分大小写）；市场 = product_id 尾缀（`数字.两位码`）；脚本桶 = 按 Unicode 区间层级判定（thai/hangul/kana/han 出现即归类，vietnamese_latin 需至少 2 个预组合字符，其余 latin/cyrillic/arabic）（代理指标，非语种识别）")
    L.append("")
    L.append("## Blob SHA 与 ChatGPT 审计值对照")
    L.append("")
    L.append("| 文件 | 实际 blob SHA | 一致 |")
    L.append("|---|---|---|")
    for fn in sorted(res["blob_check"]):
        b = res["blob_check"][fn]
        L.append(f"| {fn} | {b['actual']} | {'YES' if b['match'] else 'NO'} |")
    L.append("")

    def prod_section(title, st):
        L.append(f"## {title}")
        L.append("")
        L.append(f"- 行数: {st['rows']}；distinct product_id: {st['distinct_ids']}；重复出现 id 数: {st['ids_appearing_multiple']}；重复多余行: {st['duplicate_id_rows']}；非标准 id 行数: {st['nonstandard_id']}")
        L.append(f"- images 分类: 含 URL {st['images_url']}；本地文件名 {st['images_local']}；空 {st['images_empty']}")
        L.append(f"- 食品饮料关键词候选（标题+规格）: {st['food_candidates']}；其中设备/宠物类已排除 {st['food_excluded_equipment']}；净候选 {st['food_candidates_excl_equipment']}")
        L.append("")
        L.append("市场分布（按行）：")
        L.append("")
        L.append("| 市场 | 行数 | 占比 |")
        L.append("|---|---|---|")
        L.extend(counter_lines(st["markets"], 20))
        L.append("")
        L.append("字段非空率：")
        L.append("")
        L.append("| 字段 | 非空行数 | 非空率 |")
        L.append("|---|---|---|")
        for c in st["columns"]:
            n = st["nonempty"].get(c, 0)
            L.append(f"| {c} | {n} | {pct(n, st['rows'])} |")
        L.append("")
        L.append("主导脚本桶（每行取一种）：")
        L.append("")
        L.append("| 脚本桶 | 行数 | 占比 |")
        L.append("|---|---|---|")
        L.extend(counter_lines(st["scripts"], 12))
        L.append("")
        L.append("食品饮料候选样本（前 15）：")
        L.append("")
        for s in st["food_samples"]:
            L.append(f"- {s}")

    prod_section("商品文件 products_url", res["products_url"])
    L.append("")
    prod_section("商品文件 products_filepath", res["products_filepath"])
    L.append("")
    nd = res["nodes"]
    L.append("## KG 节点")
    L.append("")
    L.append(f"- 行数: {nd['rows']}；distinct node_id: {nd['distinct_ids']}；重复 id 数: {nd['ids_appearing_multiple']}；重复多余行: {nd['duplicate_id_rows']}")
    L.append(f"- (node_type,node_name) 重复组合数: {nd['type_name_dup_pairs']}；多余行: {nd['type_name_dup_extra_rows']}；同一 node_name 出现在多个 node_type 下的个数: {nd['names_multi_type']}")
    L.append(f"- Product 节点 distinct 名称: {nd['product_node_distinct_names']}；Product 节点名不符合 id 模式的个数: {nd['product_nodes_nonstandard_name']}；distinct node_type 总数: {len(nd['type_counts'])}")
    L.append("")
    L.append("node_type 分布（全部行，前 40 类）：")
    L.append("")
    L.append("| node_type | 行数 | 占比 |")
    L.append("|---|---|---|")
    L += counter_lines(nd["type_counts"], 40)
    L.append("")
    L.append("Product 节点名市场尾缀分布（按行）：")
    L.append("")
    L.append("| 市场 | 行数 | 占比 |")
    L.append("|---|---|---|")
    L += counter_lines(nd["product_node_markets"], 20)
    L.append("")
    L.append("节点字段非空率：")
    L.append("")
    L.append("| 字段 | 非空行数 | 非空率 |")
    L.append("|---|---|---|")
    for c in nd["columns"]:
        n = nd["nonempty"].get(c, 0)
        L.append(f"| {c} | {n} | {pct(n, nd['rows'])} |")
    t110 = nd.get("target_110805")
    ed = res["edges"]
    L.append("")
    L.append("审计关注节点 110805：")
    L.append("")
    if t110:
        L.append(f"- node_type: {t110.get('node_type')}；node_name: {t110.get('node_name')}")
        L.append(f"- description: {t110.get('description')}")
    else:
        L.append("- 未在节点文件中找到 node_id=110805")
    L.append(f"- 指向 110805 的边样本（source）: {ed['to_110805_sources']}")
    L.append(f"- 110805 发出的边样本（target）: {ed['from_110805_targets']}")
    L.append("")
    iso = res["edges_isolation"]
    L.append("## KG 边")
    L.append("")
    L.append(f"- 行数: {ed['rows']}；distinct (source,target,edge_type): {ed['distinct_edges']}；重复多余行: {ed['duplicate_edge_rows']}；自环行数: {ed['self_loops']}")
    L.append(f"- 空 source 行数: {ed['empty_src']}；空 target 行数: {ed['empty_dst']}；端点不在节点集的行：source 孤儿 {ed['src_orphan']}，target 孤儿 {ed['dst_orphan']}，任一端孤儿 {ed['either_orphan']}")
    L.append(f"- 孤立节点（从未作为端点）: {iso['isolated_nodes']}；仅作 source: {iso['source_only_nodes']}；仅作 target: {iso['target_only_nodes']}；有任意边的节点: {iso['nodes_with_any_edge']}；边端点 id 不在节点集的 distinct 数: {iso['endpoint_ids_not_in_nodes']}")
    L.append("")
    L.append("edge_type 分布：")
    L.append("")
    L.append("| edge_type | 行数 | 占比 |")
    L.append("|---|---|---|")
    L += counter_lines(ed["type_counts"], 30)
    L.append("")
    L.append("ds 分布（前 10）：")
    L.append("")
    L.append("| ds | 行数 | 占比 |")
    L.append("|---|---|---|")
    L += counter_lines(ed["ds_counts"], 10)
    L.append("")
    pc = res["product_file_cross"]
    kg = res["kg_product_overlap"]
    L.append("## 跨文件对照")
    L.append("")
    L.append(f"- 两商品文件行数: url {pc['url_rows']}，filepath {pc['filepath_rows']}")
    L.append(f"- distinct product_id: url {pc['url_distinct_ids']}，filepath {pc['filepath_distinct_ids']}，交集 {pc['intersection']}，仅 url {pc['only_in_url']}，仅 filepath {pc['only_in_filepath']}")
    L.append(f"- 交集上 images 字段字符串全等: {pc['images_equal_on_intersection']}；不同: {pc['images_differ_on_intersection']}")
    L.append(f"- 商品 id 并集: {kg['product_ids_union']}；KG 中 Product 节点 distinct 名称: {kg['kg_product_node_distinct_names']}；重叠: {kg['overlap']}；商品不在 KG: {kg['products_not_in_kg']}；KG 商品名不在商品文件: {kg['kg_product_names_not_in_products']}")
    L.append("")
    L.append("## 与 ChatGPT 审计样本结论对照（全量复核）")
    L.append("")
    L.append(f"- url 文件 images 含 URL 的行数（全量）: {res['products_url']['images_url']}（审计 300 条样本为 0）")
    L.append(f"- url 文件市场尾缀全集: {sorted(res['products_url']['markets'].keys())}（审计样本见六种尾缀）")
    L.append(f"- distinct node_type（全量）: {len(nd['type_counts'])}（README 称三类，节点表上方可见三类之外的类型）")
    L.append(f"- edge_type=has_attribute 行数（全量）: {ed['type_counts'].get('has_attribute', 0)}")
    L.append("")
    L.append("## 口径与 caveats")
    L.append("")
    L.append("- 脚本桶是占优 Unicode 区间代理，不是语种识别；混合文本每行只归一类；vietnamese_latin 只数预组合字符，分解形式会低估")
    L.append("- 食品饮料候选为关键词法下限：泰/日/韩食品词覆盖稀疏，个别短词可能误检，设备/宠物排除表不完备；候选不等于可信食品子集")
    L.append("- 市场按 product_id 尾缀计，未独立核验实际销售市场（与审计同口径）")
    L.append("- 重复属性口径：node_id 重复、(node_type,node_name) 组合重复、同名跨类型；未做语义近义合并")
    L.append("- 图片只按字段文本分类，未验证文件存在或 URL 可达")
    L.append("- 抽样说明：本报告为全量流式统计，无抽样误差项；语言分布以脚本桶代理，见上")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()