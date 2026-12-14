#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""关键词覆盖矩阵 / keyword coverage matrix.

读一批同行商品（JSON 或 CSV），用 n-gram 提词，按「想要数加权」排序，
再和我方标题比对，输出「我方没覆盖但同行在搜」的缺口表。

用法:
    python coverage.py --corpus <采集目录或文件> --ours <我方标题.txt> [--out 报告.md]
                       [--min-want 300] [--min-price 10] [--min-docs 3] [--ngram 2-6]

输入格式（自动识别）:
  JSON: [{"title": "...", "price": 29, "want": 4031}, ...]  或 {"items": [...]}
  CSV : 含 title/price/want 列（want 列名可为 want/wants/wantCount/想要）
  我方标题文件: 每行一个标题，# 开头为注释

只统计事实，不下结论。判断规则见 references/judgement-rules.md。
"""
import argparse
import csv
import glob
import io
import json
import os
import re
import statistics
import sys
from collections import defaultdict

CJK = re.compile(r"[\u4e00-\u9fff]+")
# 明显的承诺词/广告词，出现即整条 n-gram 丢弃（只做粗筛，最终由人判）
NOISE = re.compile(r"包过|保证|永久|秒发|一键|全自动|代查|引流|特价|限时|接单中|秒回")
# 纯填充词：整词命中才丢（"数据分析服务"含"服务"但本身有意义，所以只做全等匹配）
STOPWORDS = set("""
服务 各种 相关 价格 制作 结果 小时内 其他 等等 需要 可以 支持 包含 个人
我们 你们 专业 方面 情况 内容 方式 部分 问题 一起 直接 免费 售后 详情 分析等
""".split())


def load_corpus(path):
    files = []
    if os.path.isdir(path):
        for pat in ("*.json", "*.csv"):
            files += glob.glob(os.path.join(path, "**", pat), recursive=True)
    else:
        files = [path]
    items = []
    for f in files:
        try:
            if f.lower().endswith(".json"):
                with io.open(f, encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, dict):
                    data = data.get("items") or data.get("data") or []
                for it in data:
                    items.append(_norm(it))
            else:
                with io.open(f, encoding="utf-8-sig", newline="") as fh:
                    for row in csv.DictReader(fh):
                        items.append(_norm(row))
        except Exception as e:  # 单个文件坏掉不影响整体
            print("skip %s: %s" % (f, e), file=sys.stderr)
    return [i for i in items if i["title"]]


def _norm(it):
    def pick(*names):
        for n in names:
            if n in it and it[n] not in (None, ""):
                return it[n]
        for k, v in it.items():
            if str(k).lower() in [x.lower() for x in names]:
                return v
        return None

    def num(v):
        if v is None:
            return None
        m = re.search(r"-?\d+(\.\d+)?", str(v).replace(",", ""))
        return float(m.group()) if m else None

    return {
        "title": str(pick("title", "标题", "item_title") or "").strip(),
        "price": num(pick("price", "价格", "售价")),
        "want": num(pick("want", "wants", "wantCount", "想要", "想要数")),
    }


def ngrams(title, lo, hi):
    out = set()
    for run in CJK.findall(title):
        n = len(run)
        for size in range(lo, hi + 1):
            for i in range(n - size + 1):
                g = run[i:i + size]
                if NOISE.search(g) or g in STOPWORDS:
                    continue
                # 停用词的碎片（"时内"⊂"小时内"）也不是词
                if any(g != s and g in s for s in STOPWORDS):
                    continue
                out.add(g)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--ours", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--min-want", type=float, default=300)
    ap.add_argument("--min-price", type=float, default=10)
    ap.add_argument("--min-docs", type=int, default=3)
    ap.add_argument("--ngram", default="2-6")
    a = ap.parse_args()
    lo, hi = [int(x) for x in a.ngram.split("-")]

    items = load_corpus(a.corpus)
    if not items:
        print("采到 0 条——先查登录态（未登录的搜索结果是「猜你喜欢」），再换近义词。", file=sys.stderr)
        return 2

    with io.open(a.ours, encoding="utf-8") as fh:
        ours = [l.strip() for l in fh if l.strip() and not l.startswith("#")]

    stat = defaultdict(lambda: {"docs": 0, "want_sum": 0.0, "prices": [], "max_want": 0.0})
    for it in items:
        for g in ngrams(it["title"], lo, hi):
            s = stat[g]
            s["docs"] += 1
            w = it["want"] or 0
            s["want_sum"] += w
            s["max_want"] = max(s["max_want"], w)
            if it["price"] is not None:
                s["prices"].append(it["price"])

    # 子串冗余：若 A 是 B 的子串且出现次数接近，保留更长的 B
    terms = [g for g, s in stat.items() if s["docs"] >= a.min_docs]
    terms.sort(key=lambda g: (-len(g), -stat[g]["docs"]))
    kept = []
    for g in terms:
        if any(g != k and g in k and stat[g]["docs"] <= stat[k]["docs"] * 1.5 for k in kept):
            continue
        kept.append(g)

    ours_joined = "\n".join(ours)
    covered = [g for g in kept if g in ours_joined]
    gaps = []
    for g in kept:
        if g in ours_joined:
            continue
        s = stat[g]
        med = statistics.median(s["prices"]) if s["prices"] else None
        gaps.append({
            "term": g, "docs": s["docs"], "max_want": int(s["max_want"]),
            "want_sum": int(s["want_sum"]), "price_med": med,
            "ok": s["max_want"] >= a.min_want and (med is not None and med >= a.min_price),
        })
    gaps.sort(key=lambda x: (-x["max_want"], -(x["price_med"] or 0)))

    per_title = [(t, sum(1 for g in kept if g in t)) for t in ours]
    avg = (sum(n for _, n in per_title) / len(ours)) if ours else 0

    md = []
    md.append("# 关键词覆盖矩阵\n")
    md.append("- 同行商品数：%d\n- 候选词数（出现 ≥%d 次的 n-gram）：%d\n"
              % (len(items), a.min_docs, len(kept)))
    md.append("- 我方标题数：%d，覆盖 %d/%d 个候选词，平均每条约 %.1f 个\n"
              % (len(ours), len(covered), len(kept), avg))
    md.append("\n## 值得补进标题的缺口（最高想要 ≥%d 且 价中位 ≥¥%g）\n\n"
              % (a.min_want, a.min_price))
    md.append("| 词 | 同行条数 | 最高想要 | 想要合计 | 价中位 |\n|:--|--:|--:|--:|--:|\n")
    hit = [g for g in gaps if g["ok"]]
    for g in hit[:40]:
        md.append("| %s | %d | %d | %d | %s |\n"
                  % (g["term"], g["docs"], g["max_want"], g["want_sum"],
                     ("¥%g" % g["price_med"]) if g["price_med"] is not None else "—"))
    if not hit:
        md.append("| — 无（阈值内无可补词，本周如实记「无可采纳项」） | | | | |\n")
    md.append("\n## 缺口但不建议补（价中位过低=引流单，或想要数不够）\n\n")
    md.append("| 词 | 最高想要 | 价中位 | 原因 |\n|:--|--:|--:|:--|\n")
    for g in gaps:
        if g["ok"]:
            continue
        why = "价中位 <¥%g（引流单，不是我们的买家）" % a.min_price if (g["price_med"] is not None and g["price_med"] < a.min_price) else "最高想要 < %d" % a.min_want
        md.append("| %s | %d | %s | %s |\n"
                  % (g["term"], g["max_want"],
                     ("¥%g" % g["price_med"]) if g["price_med"] is not None else "—", why))
        if len(md) > 200:
            break
    md.append("\n## 我方标题逐条覆盖\n\n")
    for t, n in per_title:
        md.append("- (%d 词) %s\n" % (n, t))

    text = "".join(md)
    if a.out:
        d = os.path.dirname(os.path.abspath(a.out))
        if d and not os.path.isdir(d):
            os.makedirs(d)
        with io.open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("已写 %s（缺口 %d 个可补 / %d 个不建议补）" % (a.out, len(hit), len(gaps) - len(hit)))
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
