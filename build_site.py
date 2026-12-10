# -*- coding: utf-8 -*-
"""构建多板块站点：阵容（含主C出装）+ 强化符文 + 奖励机制（24 张表），图标全部内联。"""
import html as H
import json
import os
import re

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SITE)
DATA = os.path.join(SITE, "data")
DIST = os.path.join(SITE, "dist")
# 铲端 9 套阵容来自技能包的 decision-pack.json。仓库内有一份随版本冻结的副本
# （data/jcc_pack.json），云端构建与本机都优先读它，保证两边产物一致。
_PACK_LOCAL = os.path.join(DATA, "jcc_pack.json")
PACK = _PACK_LOCAL if os.path.exists(_PACK_LOCAL) else \
    r"C:/Users/Administrator/.workbuddy/skills/tft-coach/decision-pack.json"

STAGE = re.compile(r"^(\d-\d|\d+级|\d+人口|\d+费)")
LEAD = re.compile(r"^(命门|核心|前提|注意|关键|警告)[=＝：:]")

TAG_RULES = [
    ("经济", ["经济", "卡50", "吃利息", "存钱", "存50"]),
    ("追三", ["追三星", "三星", "大搜", "大D", "慢D", "搜"]),
    ("连胜", ["连胜", "争连胜"]),
    ("符文定阵", ["专属符文", "专属海克斯", "没符文别玩", "有专属才玩"]),
    ("解锁流", ["解锁"]),
    ("九五", ["九五", "上九", "冲九", "9级", "9人口"]),
    ("赌狗", ["赌狗", "84", "5级卡", "6级前"]),
]


def tags_of(c):
    blob = c.get("opening", "") + c.get("note", "")
    return [t for t, kws in TAG_RULES if any(k in blob for k in kws)][:3]


def phases_of(note):
    out = []
    for seg in re.split(r"[→]", note):
        for s in re.split(r"(?<=[。；])(?=\d-\d)", seg.strip()):
            s = s.strip().strip("，。 ")
            if not s:
                continue
            m = STAGE.match(s)
            if m:
                out.append({"kind": "step", "label": m.group(1), "text": s[len(m.group(1)):].strip("，。 ")})
                continue
            m2 = LEAD.match(s)
            if m2:
                out.append({"kind": "step", "label": m2.group(1), "text": s[len(m2.group(0)):].strip("，。 ")})
                continue
            out.append({"kind": "note", "label": "", "text": s})
    return out


d = json.load(open(PACK, encoding="utf-8"))
j = d["clients"]["jcc"]
# 图标：优先用拆分后的文件路径版（小体积、可缓存），回退到内联 base64
_p = os.path.join(DATA, "img_paths.json")
IMG = json.load(open(_p if os.path.exists(_p) else
                     os.path.join(DATA, "img.json"), encoding="utf-8"))
EXTERNAL = os.path.exists(_p)
enriched = {c["name"]: c for c in json.load(open(os.path.join(DATA, "comps_enriched.json"), encoding="utf-8"))}


def ikey(n):
    """奖励/装备物品名 -> (字典, 键)。svg 由前端内置绘制。"""
    if re.fullmatch(r"[\d~]+\s*金币", n):
        return ("misc", "gold")
    if "经验" in n:
        return ("svg", "exp")
    if "刷新" in n:
        return ("svg", "reroll")
    m = re.match(r"^\d星(\d)费", n)
    if m:
        return ("misc", m.group(1) + "cost")
    m = re.match(r"^(\d)费", n)
    if m:
        return ("misc", m.group(1) + "cost")
    RAND = {"随机基础装备": "component", "随机成品装备": "completed_item",
            "随机光明装备": "radiant_item", "随机神器": "artifact_item", "随机纹章": "emblem"}
    if n in RAND:
        return ("misc", RAND[n])
    if n in IMG["items"]:
        return ("items", n)
    if n in IMG.get("units", {}):
        return ("units", n)
    if n in IMG.get("augs", {}):
        return ("augs", n)
    return (None, None)


SHORT = {
    "灭世者的死亡之帽": "大帽", "蓝霸符": "蓝BUFF", "大天使之杖": "大天使",
    "朔极之矛": "青龙刀", "珠光护手": "法爆", "莫雷洛秘典": "鬼书",
    "强袭者的链枷": "强袭链枷", "鬼索的狂暴之刃": "羊刀", "最后的轻语": "轻语",
    "泰坦的坚决": "泰坦", "夜之锋刃": "夜刃", "无尽之刃": "无尽",
    "正义之手": "正义", "海妖之怒": "海妖", "适应性头盔": "适应头",
    "虚空之杖": "虚空杖", "饮血剑": "饮血", "死亡之刃": "死刃",
}


def item_obj(n, q=1):
    d_, k = ikey(n)
    o = {"n": n, "q": q}
    if n in SHORT:
        o["sn"] = SHORT[n]
    if d_:
        o["d"] = d_
        o["k"] = k
    return o


# ---------- 阵容：铲端（攻略口径）+ 云顶（实测） ----------
CLOUD = json.load(open(os.path.join(DATA, "cloud_comps.json"), encoding="utf-8"))
CMETA = CLOUD["meta"]
COMP_AUG = json.load(open(os.path.join(DATA, "comp_augments.json"), encoding="utf-8"))
TRAIT_POOL = set(IMG.get("traits", {}))
order = {"T0": 0, "T0.5": 1, "T1": 2, "T2": 3, "T3": 4}

# 装备 ID -> 中文名（build_item_map.py 产出）
ITEM_MAP = {}
_imp = os.path.join(DATA, "item_map.json")
if os.path.exists(_imp):
    ITEM_MAP = json.load(open(_imp, encoding="utf-8"))["items"]
DROP_EQ = {"TFT_Emblem_CHANGEME"}


def eq_list(unit):
    """主C装备胜率明细：翻译 + 过滤脏 ID + 补图标。"""
    out, unmap = [], []
    for e in unit.get("eq", []):
        if e["i"] in DROP_EQ:
            continue
        rec = ITEM_MAP.get(e["i"]) or {}
        zh = rec.get("zh")
        if not zh:
            unmap.append(e["i"])
            continue
        out.append({
            "n": zh, "sn": SHORT.get(zh, ""), "p": e["p"],
            "a": e["a"], "d": e["d"], "nd": e["nd"],
            "ic": IMG["items"].get(zh) or rec.get("icon", ""),
        })
    return out, unmap


UNMAP_EQ = set()

comps = []
for c in j["comps"]:
    e = enriched.get(c["name"], {"units": [], "traits": [], "items": [], "itemWho": ""})
    code = (c.get("code") or "").strip()
    ok = bool(code) and len(code) > 20 and "TFTSet" not in code
    comps.append({
        "name": c["name"], "tier": c["tier"], "end": "jcc", "src": "铲端",
        "code": code if ok else "",
        "opening": c.get("opening", ""), "note": c.get("note", ""),
        "phases": phases_of(c.get("note", "")), "tags": tags_of(c),
        "units": e["units"], "traits": e["traits"],
        "itemWho": e.get("itemWho", ""),
        "items": [item_obj(i["n"]) for i in e.get("items", [])],
        "cloud": c.get("cloud"),
        "rec": COMP_AUG.get("铲端|" + c["name"], []),
    })

for c in CLOUD["comps"]:
    pre = c["name"].split("·")[0]
    pre = "KDA" if pre in ("K/DA", "KDA") else pre
    tr = [pre] if pre in TRAIT_POOL else []
    mc = next((u for u in c["units"] if u["mc"]), None)
    eqs, unmap = eq_list(mc) if mc else ([], [])
    UNMAP_EQ.update(unmap)
    comps.append({
        "name": c["name"], "tier": c["tier"], "end": "pc", "src": "云端",
        "code": "", "opening": "", "note": "", "phases": [], "tags": [],
        "units": [{"n": u["n"], "c": u["c"]} for u in c["units"]],
        "uinfo": c["units"], "traits": tr,
        "itemWho": mc["n"] if mc else "", "items": [],
        "eqs": eqs, "eqWho": mc["n"] if mc else "",
        "m": {"avp": c["avp"], "top4": c["top4"], "top1": c["top1"],
              "play": c["play"], "n": c["n"], "adj": c["adj"], "conf": c["conf"]},
        "rec": COMP_AUG.get("云端|" + c["name"], []),
    })

comps.sort(key=lambda x: (x["end"] != "jcc", order.get(x["tier"], 9),
                          -(x["m"]["play"] if x.get("m") else 0)))

augs = json.load(open(os.path.join(DATA, "augments.json"), encoding="utf-8"))
amap = {a["name"]: a for a in augs}


def clean_desc(s):
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", H.unescape(s)).strip()


def stage_key(a):
    st = a["offered"] or []
    return min(st) if st else "9-9"


RAR_ORDER = {"棱彩": 0, "黄金": 1, "白银": 2}
for a in augs:
    a["desc"] = clean_desc(a["desc"])
augs.sort(key=lambda a: (RAR_ORDER[a["rarity"]], stage_key(a), a["name"]))
RAR_OF_AUG = {a["name"]: a["rarity"] for a in augs}
OFF_OF_AUG = {a["name"]: " / ".join(a["offered"]) for a in augs}

# 符文名 -> 奖励表 slug（同一张表对应多个符文）
TBL_OF_AUG = {}
for a in augs:
    if a.get("table"):
        TBL_OF_AUG.setdefault(a["name"], a["table"].split("/")[-1])

aug_list = [{"n": a["name"], "d": a["desc"], "r": a["rarity"],
             "o": a["offered"], "t": TBL_OF_AUG.get(a["name"], "")} for a in augs]

# ---------- 奖励表 ----------
raw_tables = json.load(open(os.path.join(DATA, "rewards_all.json"), encoding="utf-8"))["tables"]
tables = []
for t in raw_tables:
    ty = t["type"]
    if ty == "sections":
        has_item = any(c["items"] for s in t["sections"] for r in s["rows"] for c in r)
        ty = "items" if has_item else "text"
    e = {"s": t["slug"], "t": t["t"], "d": t["d"], "ty": ty,
         "dup": bool(t.get("dup")), "same": t.get("sameAs", "")}
    # 对应符文（取名字最像的那个）
    e["aug"] = next((n for n, s in TBL_OF_AUG.items() if s == t["slug"]), "")
    e["rar"] = RAR_OF_AUG.get(e["aug"], "")
    e["off"] = OFF_OF_AUG.get(e["aug"], "")
    if ty in ("items", "text"):
        secs = []
        ncol = 1
        for s in t["sections"]:
            for r in s["rows"]:
                ncol = max(ncol, len(r))
            rows = []
            for r in s["rows"]:
                rows.append([{"x": c["text"],
                              "it": [item_obj(i["n"], i["q"]) for i in c["items"]]} for c in r])
            secs.append({"l": s["label"], "h": s["head"], "rows": rows})
        if len(secs) > 1 and all(not x["l"] for x in secs):
            for i, x in enumerate(secs):
                x["l"] = f"表 {i + 1}"
        e["secs"] = secs
        e["c"] = ncol
        e["wide"] = ncol >= 4 or len(secs) >= 3 or sum(len(x["rows"]) for x in secs) >= 20
        e["n"] = sum(len(s["rows"]) for s in secs)
    elif ty == "units":
        e["units"] = [{"n": u["n"], "e": u["e"]} for u in t["units"]]
        e["n"] = len(e["units"])
    else:
        e["groups"] = [{"l": g["label"],
                        "rows": [{"a": r["aug"], "u": r["u"], "c": r["c"]} for r in g["rows"]]}
                       for g in t["groups"]]
        e["n"] = sum(len(g["rows"]) for g in e["groups"])
    tables.append(e)

# 排序：常看的表在前（金蛋/混沌/意料之外…），其余按类型与条目数
TY_ORDER = {"items": 0, "units": 1, "tours": 2, "text": 3}
PRIORITY = ["golden-egg", "call-to-chaos", "expected-unexpectedness", "magic-roll",
            "slightly-magic-roll", "booster-box", "booster-pack", "reunion-show",
            "star-power", "unearthed-treasure", "trait-ladder", "high-rolling",
            "cheat-code", "expedition", "warpath", "stats-on-stats", "bundle-o-shrooms",
            "prismatic-tours", "backline-blueprint", "frontline-foundation",
            "missed-connections", "booster-pack-plus", "booster-pack-plus-plus",
            "reunion-show-ii"]


def _order(t):
    pr = PRIORITY.index(t["s"]) if t["s"] in PRIORITY else 99
    return (TY_ORDER[t["ty"]], pr, t["n"], t["s"])


tables.sort(key=_order)

# ---------- 装备排行（全部弈子聚合，云顶板块专属） ----------
IR = json.load(open(os.path.join(DATA, "item_rank.json"), encoding="utf-8"))
equips = IR["items"]
emblems = IR.get("emblems", [])
thin = IR.get("thin", [])
for e in equips + emblems + thin:
    # 图标走本地映射，缺图留空由前端画占位
    e["ic"] = IMG.get("items", {}).get(e["n"], "")
print(f"装备排行 {len(equips)} 件成品｜纹章专属 {len(emblems)}｜样本不足 {len(thin)}"
      f"｜缺图标 {sum(1 for e in equips + emblems if not e['ic'])}")

DATA_JSON = {"comps": comps, "augs": aug_list, "tables": tables,
             "equips": equips, "emblems": emblems, "thin": thin,
             "irMeta": IR["meta"],
             "nItems": sum(1 for t in tables if t["ty"] == "items"),
             "meta": {"patch": CMETA.get("patch", ""), "collected": CMETA.get("collected", ""),
                      "source": CMETA.get("source", ""), "scope": CMETA.get("scope", ""),
                      "nJcc": sum(1 for c in comps if c["end"] == "jcc"),
                      "nPc": sum(1 for c in comps if c["end"] == "pc")}}

# ---------- 趋势（snapshot.py / trend.py 产出，缺失时页面显示"积累中"） ----------
_tp = os.path.join(DATA, "trend.json")
TREND = json.load(open(_tp, encoding="utf-8")) if os.path.exists(_tp) else \
    {"meta": {"days": 0, "prev": "", "latest": "", "patchChanged": False}, "comps": {}}
DATA_JSON["trend"] = TREND

# 详情页 slug：首页卡片要能链到 /comps/<slug>.html
from slugs import slug_for  # noqa: E402
for _i, _c in enumerate(comps):
    _c["slug"] = slug_for(_c["end"], _c["name"], _i)

# 给 build_pages.py 复用同一份数据，避免两处数字对不上
sd = {"comps": comps, "meta": DATA_JSON["meta"], "trend": TREND, "irMeta": IR["meta"]}
json.dump(sd, open(os.path.join(DATA, "site_data.json"), "w", encoding="utf-8"),
          ensure_ascii=False)
print("趋势：历史 %d 天%s" % (TREND.get("meta", {}).get("days", 0),
                          ("（较 %s）" % TREND["meta"]["prev"]) if TREND.get("meta", {}).get("prev") else "（首日，明天起可对比）"))

tpl = open(os.path.join(SITE, "template.html"), encoding="utf-8").read()
html = tpl.replace("/*__DATA__*/", json.dumps(DATA_JSON, ensure_ascii=False))
html = html.replace("/*__IMG__*/", json.dumps(IMG, ensure_ascii=False))
os.makedirs(DIST, exist_ok=True)
out = os.path.join(DIST, "index.html")
open(out, "w", encoding="utf-8").write(html)

if EXTERNAL:
    print(f"index.html {os.path.getsize(out)/1024:.0f} KB（图标外置，共 {sum(len(v) for v in IMG.values())} 张）")
else:
    print(f"index.html {os.path.getsize(out)/1024:.0f} KB（图标内联）")
print(f"阵容 {len(comps)} 套（铲端 {DATA_JSON['meta']['nJcc']} / 云顶 {DATA_JSON['meta']['nPc']}，"
      f"有码 {sum(1 for c in comps if c['code'])}，有出装 {sum(1 for c in comps if c['items'])}，"
      f"有推荐符文 {sum(1 for c in comps if c['rec'])}）"
      f"｜符文 {len(aug_list)} 条｜奖励表 {len(tables)} 张")
no_icon = sorted({i["n"] for t in tables for s in t.get("secs", []) for r in s["rows"]
                  for c in r for i in c["it"] if "k" not in i})
print("无图标物品", len(no_icon), no_icon[:12])

eq_c = sum(1 for c in comps if c.get("eqs"))
eq_n = sum(len(c["eqs"]) for c in comps if c.get("eqs"))
print(f"主C装备表 {eq_c} 套 / {eq_n} 条明细", end="")
if UNMAP_EQ:
    print("｜未映射 ID:", sorted(UNMAP_EQ))
else:
    print("｜未映射 0")
noic = sorted({e["n"] for c in comps for e in c.get("eqs", []) if not e["ic"]})
if noic:
    print("装备缺图标:", noic)
