# -*- coding: utf-8 -*-
"""PCBA × CCC 验证包判定器：只认填了的表，缺一项就拒绝出结论。

用法：
  python3 packs/pcba-ccc/decide.py                       # 读本目录 probe3.csv / lot60.csv
  python3 packs/pcba-ccc/decide.py --probe x.csv --lot y.csv
  python3 packs/pcba-ccc/decide.py --json                # 机器可读

四门：
  F1 致命缺陷   3 件里任何一件开路/短路/焊盘脱落 → 不成立
  F2 返工率     60 件里 k 件返工/功能失效；要求 95% 单侧上界 < 5%（k=0 时上界 4.87%）
  F3 成本偏差   实测到厂均价 vs 内核估算 331.9（3 件档）偏差 ≤25%
  F4 证据       该格公开证据 ≥2 条独立来源，否则“不进推荐”（不是不成立）
"""
import argparse
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCHEMA = json.load(open(os.path.join(HERE, "schema.json"), encoding="utf-8"))

KERNEL = SCHEMA["kernel_estimate"]["qty3_per_unit"]
COST_TOL = SCHEMA["thresholds"]["F3_cost_deviation"]["max_pct"]
RATE_MAX = 0.05
CRIT = ("开路", "短路", "焊盘脱落", "open", "short", "pad lift")


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp_upper(k, n, alpha=0.05):
    """Clopper-Pearson 单侧上界：解 P(X≤k | p)=α，二分即可，无需 scipy。"""
    if n <= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binom_cdf(k, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def read_csv(p, cols):
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = list(csv.DictReader(f))
    missing = [c for c in cols if c not in (r[0].keys() if r else [])]
    if missing:
        raise ValueError("表头缺列：" + "、".join(missing))
    return r


def _filled(rows, req, stage):
    blanks = []
    for i, row in enumerate(rows):
        for c in req:
            if not str(row.get(c, "")).strip():
                blanks.append("%s 第 %d 行缺 %s" % (stage, i + 1, c))
    return blanks


def evidence_count():
    p = os.path.join(ROOT, "data", "hypergraph.json")
    if not os.path.exists(p):
        return 0
    edges = json.load(open(p, encoding="utf-8"))["edges"]
    urls = {e["url"] for e in edges if "proc:pcba" in e["sup"] and "cert:CCC" in e["sup"]}
    return len(urls)


def decide(probe, lot):
    out = {"cell": "pcba×CCC", "gates": {}, "verdict": None, "notes": []}

    # 完整性：先拒绝，再计算（顺序很重要）
    b1 = _filled(probe, SCHEMA["required_probe"], "probe3")
    b2 = _filled(lot, SCHEMA["required_lot"], "lot60")
    if b1 or b2:
        out["verdict"] = "INCOMPLETE"
        out["notes"] = (b1 + b2)[:8]
        out["notes"].append("未填完不出结论——这是设计，不是 bug")
        return out

    # F1
    crit_hits = [r["sample_id"] for r in probe
                 if any(w in str(r["critical_defect"]).lower() for w in CRIT)]
    out["gates"]["F1"] = {"pass": not crit_hits, "hits": crit_hits}

    # F2
    bad = [r["sample_id"] for r in lot if str(r["rework_flag"]).strip().upper() == "Y"
           or str(r["functional_test"]).strip().upper() != "PASS"]
    n = len(lot)
    k = len(bad)
    up = cp_upper(k, n)
    out["gates"]["F2"] = {"pass": n >= 59 and up < RATE_MAX, "n": n, "k": k,
                          "upper95": round(up, 4), "bad_ids": bad[:5],
                          "note": "样本不足 59 件时上界不可信" if n < 59 else ""}

    # F3
    costs = []
    for r in probe:
        try:
            costs.append(float(r["actual_landed_cost_cny"]))
        except Exception:
            pass
    mean = sum(costs) / len(costs) if costs else 0
    dev = abs(mean - KERNEL) / KERNEL if KERNEL else 1
    out["gates"]["F3"] = {"pass": bool(costs) and dev <= COST_TOL,
                          "mean": round(mean, 1), "kernel": KERNEL, "dev": round(dev, 4)}

    # F4（不成立 vs 不进推荐，分开）
    e = evidence_count()
    out["gates"]["F4"] = {"pass": e >= 2, "edges": e, "kind": "evidence"}

    fails = [k2 for k2, g in out["gates"].items() if not g["pass"]]
    out["verdict"] = "PASS" if not fails else ("NO_EVIDENCE" if fails == ["F4"] else "FAIL")
    out["failed_gates"] = fails
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", default=os.path.join(HERE, "probe3.csv"))
    ap.add_argument("--lot", default=os.path.join(HERE, "lot60.csv"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    s = SCHEMA
    probe = read_csv(a.probe, s["probe3_columns"])
    lot = read_csv(a.lot, s["lot60_columns"])
    r = decide(probe, lot)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("格子 %s → 判定 %s" % (r["cell"], r["verdict"]))
        for g, v in r["gates"].items():
            print("  %s %s  %s" % (g, "PASS" if v["pass"] else "FAIL", {k: x for k, x in v.items() if k != "pass"}))
        for n in r.get("notes", []):
            print("  ·", n)
        print("  失败门：", ", ".join(r.get("failed_gates", []) or ["无"]))
    return 0 if r["verdict"] in ("PASS", "NO_EVIDENCE") else 1


if __name__ == "__main__":
    sys.exit(main())
