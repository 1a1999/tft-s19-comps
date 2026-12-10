# -*- coding: utf-8 -*-
"""比对 27 条铲端阵容与 S19 素材库名单，找出混入的旧赛季内容。"""
import json
import os
import re

ASSETS = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40/assets_s19"
PACK = r"C:/Users/Administrator/.workbuddy/skills/tft-coach/decision-pack.json"


def names(sub):
    p = os.path.join(ASSETS, sub)
    return [f[:-4] for f in os.listdir(p) if f.endswith(".png")]


UNITS = names("弈子")
TRAITS = names("羁绊")

# 已知不是 S19 的旧赛季术语（人工补充，命中即为铁证）
LEGACY = [
    "地狱火", "希维尔", "神谕", "黑荆棘", "婕", "海魔", "重装", "布娜",
    "天煞", "劫", "摘星", "观星", "木灵", "牧羊", "龙王", "娜美",
    "新星", "千珏", "剑魔", "月男", "豹女", "日月双蚀", "峡谷巨龙",
    "野怪", "魔沼蛙", "九五", "莎弥拉", "日蚀", "三板甲", "努努",
    "宇宙大爆炸", "小木灵", "蔷薇", "一刀流", "蛇女", "金派", "婕飞",
    "顺流而下", "全员四星", "机甲", "律动", "冷门",
]

d = json.load(open(PACK, encoding="utf-8"))
comps = d["clients"]["jcc"]["comps"]

print(f"S19 素材库：弈子 {len(UNITS)} 个 / 羁绊 {len(TRAITS)} 个\n")
print(f"{'#':>2} {'T':<4} {'阵容名':<14} {'弈子命中':>7} {'羁绊命中':>7} {'旧词':<30}")
print("-" * 92)

rows = []
for i, c in enumerate(comps):
    blob = " ".join(str(c.get(k, "")) for k in ("name", "opening", "note"))
    hit_u = [u for u in UNITS if u in blob]
    hit_t = [t for t in TRAITS if t in blob]
    leg = [w for w in LEGACY if w in blob]
    # 阵容标题里若带了旧词，权重更高
    title_leg = [w for w in LEGACY if w in c.get("name", "")]
    rows.append({
        "i": i, "tier": c.get("tier"), "name": c.get("name"),
        "units": hit_u, "traits": hit_t, "legacy": leg, "title_leg": title_leg,
    })
    print(f"{i:>2} {c.get('tier',''):<4} {c.get('name','')[:13]:<14} "
          f"{len(hit_u):>7} {len(hit_t):>7} {','.join(leg)[:30]:<30}")

print("\n=== 判定 ===")
keep, suspect, drop = [], [], []
for r in rows:
    if r["title_leg"]:
        drop.append(r)
    elif len(r["legacy"]) >= 2 and len(r["units"]) <= 1:
        drop.append(r)
    elif len(r["units"]) == 0:
        drop.append(r)
    elif len(r["legacy"]) >= 2:
        suspect.append(r)
    else:
        keep.append(r)

for tag, group in (("保留", keep), ("待定", suspect), ("剔除", drop)):
    print(f"\n[{tag}] {len(group)} 条")
    for r in group:
        print(f"  {r['i']:>2} {r['name']} ｜S19弈子:{','.join(r['units']) or '无'} "
              f"｜旧词:{','.join(r['legacy']) or '无'}")
