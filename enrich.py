# -*- coding: utf-8 -*-
"""为每套阵容抽取弈子与羁绊（用 assets_s19 名单做最长匹配，避免「洛」误命中「洛克」）。"""
import json
import os
import re

BASE = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40"
ASSETS = os.path.join(BASE, "assets_s19")
PACK = r"C:/Users/Administrator/.workbuddy/skills/tft-coach/decision-pack.json"
OUT = os.path.join(BASE, "tft_site", "data", "comps_enriched.json")

UNITS = [f[:-4] for f in os.listdir(os.path.join(ASSETS, "弈子")) if f.endswith(".png")]
TRAITS = [f[:-4] for f in os.listdir(os.path.join(ASSETS, "羁绊")) if f.endswith(".png")]
UNITS.sort(key=len, reverse=True)
TRAITS.sort(key=len, reverse=True)

# 费用解析：「娑娜(7)」「吉格斯*(1)」「德莱文*(3)」
COST = re.compile(r"([\u4e00-\u9fa5A-Za-z·]+)\*?\((\d)\)")


def scan(text, pool):
    """返回 [(名字, 位置)]，长名优先且不重叠。"""
    used = [False] * len(text)
    hits = []
    for nm in pool:
        start = 0
        while True:
            i = text.find(nm, start)
            if i < 0:
                break
            if not any(used[i:i + len(nm)]):
                hits.append((nm, i))
                for k in range(i, i + len(nm)):
                    used[k] = True
                start = i + len(nm)
            else:
                start = i + 1
    hits.sort(key=lambda x: x[1])
    return [h[0] for h in hits]


def costs_of(text):
    return {m.group(1).strip("*/"): int(m.group(2)) for m in COST.finditer(text)}


def norm_trait(x):
    """把简称/写法差异归一到素材库正式名。"""
    x = x.replace("K/DA", "KDA").strip()
    if x in TRAITS:
        return x
    cand = [t for t in TRAITS if t.startswith(x) or x.startswith(t)]
    return cand[0] if cand else None


def head_traits(name):
    head = name.split("·")[0].replace("K/DA", "KDA")
    out = []
    if head in ("摇滚射手",):
        out = ["摇滚恶魔", "花式射手"]
    elif "&" in head:
        out = [head]
    else:
        t = norm_trait(head)
        if t:
            out = [t]
    return [t for t in (norm_trait(o) for o in out) if t]


def dedup(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


d = json.load(open(PACK, encoding="utf-8"))
j = d["clients"]["jcc"]
groups = [("铲端", j["comps"]), ("云端", j.get("comps_cloud", []))]

out = []
for src, comps in groups:
    for c in comps:
        blob = " ".join(str(c.get(k, "")) for k in ("name", "opening", "note")).replace("K/DA", "KDA")
        units = dedup(scan(blob, UNITS))
        traits = dedup(head_traits(c["name"]) + [t for t in (norm_trait(x) for x in scan(blob, TRAITS)) if t])
        costs = costs_of(c.get("opening", ""))
        out.append({
            "name": c["name"],
            "tier": c["tier"],
            "src": src,
            "units": [{"n": u, "c": costs.get(u)} for u in units],
            "traits": traits[:4],
        })

json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"{'阵容':<20} {'弈子':<46} 羁绊")
for c in out:
    u = " ".join(x["n"] + (f"({x['c']})" if x["c"] else "") for x in c["units"])
    print(f"{c['name'][:19]:<20} {u[:45]:<46} {'/'.join(c['traits'])}")
print("\n素材库可用弈子", len(UNITS), "羁绊", len(TRAITS))
