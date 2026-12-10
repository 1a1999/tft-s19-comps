# -*- coding: utf-8 -*-
"""把云顶实测里所有弈子的装备明细汇总成「装备排行」，落盘 data/item_rank.json。

为什么要加权而不是简单平均：
  同一件装备会出现在多个弈子、多套阵容里，各处的样本量差别极大（主C 几千场、
  冷门弈子几十场）。直接平均会被小样本拉偏，所以按估算场次加权：

    est = 阵容场次 × 弈子在该阵容的出现率 × 该弈子带这件装备的出场率

字段口径：
  necessity  必要性 = 缺了这件装备时平均名次会下滑多少，越高越不可或缺（本榜排序依据）
  delta      名次差 = 带了它之后的名次变化，**负数更好**
  两者口径不同：必要性是"缺了会怎样"，delta 是"带了会怎样"。出场率高但必要性低
  ＝带的人多、缺了却不掉名次，说明可替代，这正是「心理安慰」的判定依据。

产物：
  meta     采集时间 / 补丁 / 样本门槛
  items    已排好序的装备列表（含分档、关联弈子）
  skipped  被排除的条目及原因（占位符、基础组件、样本不足）
"""
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SITE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SITE, "data")

# 样本门槛：低于此值的装备不进主榜（只列在「样本不足」里）
MIN_GAMES = 1000
# 热度分位：热度进入前 40% 且必要性为负 → 心理安慰
HOT_PCT = 0.40
# 被低估：必要性 ≥ 0.15 但热度在后 50%
UNDER_PCT = 0.50

KIND_ORDER = {"成品装备": 0, "纹章": 1, "专属装备": 2, "基础组件": 3}


def kind_of(api):
    if api.startswith("DA_Component_"):
        return "基础组件"
    if api.endswith("_Emblem"):
        return "纹章"
    if "UniqueItem" in api or "Unique" in api:
        return "专属装备"
    return "成品装备"


def main():
    comps = json.load(open(os.path.join(DATA, "cloud_comps.json"), encoding="utf-8"))["comps"]
    imap = json.load(open(os.path.join(DATA, "item_map.json"), encoding="utf-8"))["items"]

    agg = {}
    skipped = []
    for c in comps:
        for u in c["units"]:
            for e in u["eq"]:
                api = e["i"]
                # 占位符 / 未映射 / 基础组件 都不进主榜
                if api == "TFT_Emblem_CHANGEME" or api not in imap:
                    if api not in [s["i"] for s in skipped]:
                        skipped.append({"i": api, "why": "占位符或未映射"})
                    continue
                k = kind_of(api)
                if k == "基础组件":
                    if api not in [s["i"] for s in skipped]:
                        skipped.append({"i": api, "why": "基础组件不参与排行", "n": imap[api].get("zh")})
                    continue
                est = c["n"] * (u["f"] / 100.0) * (e["p"] / 100.0)
                a = agg.setdefault(api, {"g": 0.0, "gs": 0.0, "nd": 0.0,
                                         "d": 0.0, "ar": 0.0, "units": []})
                a["g"] += est
                a["gs"] += est * e["nd"]
                a["nd"] += est * e["nd"]
                a["d"] += est * e["d"]
                a["ar"] += est * e["a"]
                a["units"].append({
                    "n": u["n"], "c": c["name"], "t": c["tier"],
                    "p": e["p"], "nd": e["nd"], "d": e["d"],
                    "mc": bool(u["mc"]), "est": est,
                })

    rows = []
    for api, a in agg.items():
        g = a["g"]
        if g < 1:
            continue
        uniq = {}
        for x in a["units"]:
            uniq.setdefault(x["n"], {"n": x["n"], "est": 0.0, "nd": 0.0, "ndw": 0.0, "mc": False})
            r = uniq[x["n"]]
            r["est"] += x["est"]
            r["ndw"] += x["est"] * x["nd"]
            r["mc"] = r["mc"] or x["mc"]
        ulist = []
        for r in uniq.values():
            ulist.append({"n": r["n"], "mc": r["mc"],
                          "nd": round(r["ndw"] / r["est"], 2) if r["est"] else 0,
                          "est": round(r["est"])})
        ulist.sort(key=lambda z: -z["est"])
        rows.append({
            "i": api,
            "n": imap[api]["zh"],
            "icon": imap[api].get("icon", ""),
            "k": kind_of(api),
            "nd": round(a["nd"] / g, 3),
            "d": round(a["d"] / g, 2),
            "a": round(a["ar"] / g, 2),
            "g": round(g),
            "nu": len(ulist),
            "u": ulist[:6],
        })

    rows.sort(key=lambda z: -z["nd"])
    total_g = sum(r["g"] for r in rows)
    for r in rows:
        r["share"] = round(r["g"] / total_g * 100, 1) if total_g else 0

    # 分档（按必要性绝对值，阈值固定，便于解释）
    def tier_of(nd):
        if nd >= 0.20:
            return "强核心"
        if nd >= 0.12:
            return "核心"
        if nd >= 0.05:
            return "一般"
        return "可替代"

    for r in rows:
        r["lab"] = tier_of(r["nd"])

    # 结论标签：用得多的低必要性＝心理安慰；有效但用得少＝被低估
    # 纹章/专属是阵营限定物品，不参与这两个结论（它们只在对应阵容里才有意义）
    HOT = 30000      # 估算场次进这个量级才算"大家都在带"
    COLD = 6000      # 低于这个量级算"用得少"
    for r in rows:
        tag = None
        if r["k"] == "成品装备":
            if r["g"] >= HOT and r["nd"] < 0.05:
                tag = "心理安慰"
            elif r["nd"] >= 0.15 and r["g"] < COLD:
                tag = "被低估"
        r["tag"] = tag

    # 分三组：成品装备主榜 / 纹章与专属（阵营限定，不与其他装备横比）/ 样本不足
    def is_emblem(r):
        return r["k"] in ("纹章", "专属装备")

    thin = [r for r in rows if r["g"] < MIN_GAMES]
    solid = [r for r in rows if r["g"] >= MIN_GAMES]
    main_items = [r for r in solid if not is_emblem(r)]
    emblems = [r for r in solid if is_emblem(r)]
    for i, r in enumerate(main_items, 1):
        r["rank"] = i
    for r in emblems:
        r["rank"] = 0

    meta = {
        "built": json.load(open(os.path.join(DATA, "cloud_comps.json"),
                                encoding="utf-8"))["meta"]["collected"][:16],
        "patch": json.load(open(os.path.join(DATA, "cloud_comps.json"),
                                encoding="utf-8"))["meta"]["patch"],
        "minGames": MIN_GAMES,
        "nItems": len(main_items),
        "nEmblems": len(emblems),
        "nThin": len(thin),
        "totalGames": round(total_g),
    }
    json.dump({"meta": meta, "items": main_items, "emblems": emblems,
               "thin": thin, "skipped": skipped},
              open(os.path.join(DATA, "item_rank.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("成品装备 %d 条｜纹章专属 %d 条｜样本不足 %d 条｜排除 %d"
          % (len(main_items), len(emblems), len(thin), len(skipped)))
    print("%-4s %-14s %9s %7s %8s %5s %s"
          % ("#", "装备", "必要性", "Δ", "场次", "弈子", "结论"))
    for r in main_items:
        print("%-4d %-14s %+9.2f %+7.2f %8d %5d %s"
              % (r["rank"], r["n"], r["nd"], r["d"], r["g"], r["nu"],
                 (r["lab"] + ("　" + r["tag"] if r["tag"] else ""))))
    if emblems:
        print("\n纹章 / 专属（阵营限定）")
        for r in emblems:
            print("     %-14s %+9.2f %+7.2f %8d %5d"
                  % (r["n"], r["nd"], r["d"], r["g"], r["nu"]))
    if thin:
        print("\n样本不足，不入榜")
        for r in thin:
            print("     %-14s %+9.2f %8d" % (r["n"], r["nd"], r["g"]))


if __name__ == "__main__":
    main()
