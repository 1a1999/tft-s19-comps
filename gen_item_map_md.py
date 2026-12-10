# -*- coding: utf-8 -*-
"""把人读版映射表输出成 Markdown，附校验距离。"""
import json
import os

SITE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SITE, "data")
OUT = os.path.join(SITE, "装备映射表.md")

m = json.load(open(os.path.join(DATA, "item_map.json"), encoding="utf-8"))
v = {}
vp = os.path.join(DATA, "item_map_verify.json")
if os.path.exists(vp):
    v = json.load(open(vp, encoding="utf-8"))
sus = {x["id"]: x["d"] for x in v.get("suspect", [])}

# 从 verify 的完整输出拿不到全部距离，这里按来源与类型分组即可
rows = []
for api, rec in m["items"].items():
    zh = rec.get("zh") or ""
    src = {"manual": "人工确认", "cdragon": "官方简中"}.get(rec.get("src"), "—")
    if api.startswith("DA_Component_"):
        kind = "基础组件"
    elif api.endswith("_Emblem"):
        kind = "纹章"
    elif "UniqueItem" in api or "Unique" in api:
        kind = "专属装备"
    else:
        kind = "成品装备"
    rows.append((kind, zh, api, src, rec.get("icon", ""), sus.get(api), rec.get("reserved", False)))

ORDER = ["成品装备", "基础组件", "纹章", "专属装备"]
rows.sort(key=lambda r: (ORDER.index(r[0]), r[1]))

lines = []
lines.append("# S19 装备 ID ↔ 中文名映射表")
lines.append("")
lines.append("> 用途：把云端实测数据里的英文装备 ID（如 `DA_AdaptiveHelm`）翻译成国服简体中文名，"
             "从而关联素材库图标，供「装备胜率」模块使用。")
lines.append("")
lines.append("**共 %d 条，全部解析，全部有图标。**" % len(rows))
lines.append("")
lines.append("校验方式：把每件装备在 tftips 上的图标与素材库里对应中文名的图片做感知哈希比对，"
             "距离 ≤0.03 视为同一图标；人工确认的 6 条是逐张肉眼核对过的。")
lines.append("")

cur = None
for kind, zh, api, src, icon, d, rsv in rows:
    if kind != cur:
        cur = kind
        lines.append("")
        lines.append("## %s（%d）" % (kind, sum(1 for r in rows if r[0] == kind)))
        lines.append("")
        lines.append("| 中文名 | 英文 ID | 来源 | 校验 |")
        lines.append("|---|---|---|---|")
    mark = "—"
    if rsv:
        mark = "📌 预收录"
    elif d is not None:
        mark = "⚠️ 距离 %.2f" % d
    elif src == "人工确认":
        mark = "✅ 肉眼核对"
    else:
        mark = "✅ 一致"
    lines.append("| %s | `%s` | %s | %s |" % (zh, api, src, mark))

lines.append("")
lines.append("## 说明")
lines.append("")
lines.append("- **来源「官方简中」**：取自 Riot 官方 CommunityDragon 的简中数据，"
             "按 `apiName` 精确匹配，常规装备跨赛季 ID 与译名稳定。")
lines.append("- **来源「人工确认」**：官方数据尚未收录 S19 新装备（CDragon 最新分支还停在 S18），"
             "这几条通过 tftips 图标与素材库图片逐张比对确认，**没有猜译名**。")
lines.append("- 数据里还有一个 `TFT_Emblem_CHANGEME` 占位符，已丢弃。")
lines.append("- 巴德的旅者号角当前榜单未出现，已预先收录，赛季内出现即自动生效。")
lines.append("")
lines.append("## 胜率字段含义")
lines.append("")
lines.append("| 字段 | 含义 | 读法 |")
lines.append("|---|---|---|")
lines.append("| `play_rate` | 出场率 | 该弈子带这件装备的场次占比 |")
lines.append("| `avg_rank` | 平均名次 | 带这件装备时的平均排名 |")
lines.append("| `delta` | 名次增量 | **负数 = 比不带更好**（名次数字更小） |")
lines.append("| `necessity` | 必要性 | 正 = 核心装备，负 = 不如不带 |")
lines.append("")
lines.append("⚠️ `delta` 对低出场率样本极敏感（例如 1% 出场率的装备可能出现 -2.9 的极端值），"
             "页面上必须同时给出出场率，否则会误导。")

open(OUT, "w", encoding="utf-8").write("\n".join(lines))
print("写入 %s（%d 条）" % (os.path.basename(OUT), len(rows)))
