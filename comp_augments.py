# -*- coding: utf-8 -*-
"""符文 × 阵容适配矩阵：用可解释的规则匹配，给每套阵容挑出该抢的符文。

评分（全部来自文本证据，不编造）：
  +3.0  符文效果里直接点名阵容里的某张弈子
  +2.5  符文效果里点到阵容的羁绊
  +1.5  机制与阵容节奏匹配（追三/经济/九五/连胜）
  +1.0  费用描述与主C费用吻合
  +0.5  是纹章类（定向强化，命中羁绊时附加值）

输出 data/comp_augments.json：{"铲端|阵容名": [{n,r,s,why,o}], ...}
"""
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40"
SITE = os.path.join(BASE, "tft_site")
DATA = os.path.join(SITE, "data")
PACK = r"C:/Users/Administrator/.workbuddy/skills/tft-coach/decision-pack.json"

TAG_RULES = [
    ("追三", ["追三星", "三星", "大搜", "大D", "慢D", "搜"]),
    ("经济", ["经济", "卡50", "吃利息", "存钱", "存50"]),
    ("九五", ["九五", "上九", "冲九", "9级", "9人口"]),
    ("连胜", ["连胜", "争连胜"]),
]

MECH = {
    "追三": (["三星", "3星", "复制器", "刷新商店", "重抽"], "配合追三节奏"),
    "经济": (["金币", "利息", "存款", "存款上限"], "配合经济运营"),
    "九五": (["经验", "升级", "人口"], "配合冲九节奏"),
    "连胜": (["连胜", "战斗", "伤害"], "配合连胜滚雪球"),
}

ID2NAME = {"KDA": "KDA"}


def main():
    augs = json.load(open(os.path.join(DATA, "augments.json"), encoding="utf-8"))
    enriched = {c["name"]: c for c in
                json.load(open(os.path.join(DATA, "comps_enriched.json"), encoding="utf-8"))}
    pack = json.load(open(PACK, encoding="utf-8"))["clients"]["jcc"]
    cloud = json.load(open(os.path.join(DATA, "cloud_comps.json"), encoding="utf-8"))["comps"]
    traits_pool = set(json.load(open(os.path.join(DATA, "img_paths.json"),
                                    encoding="utf-8")).get("traits", {}))

    def clean(s):
        s = re.sub(r"<br\s*/?>", " ", s)
        s = re.sub(r"<[^>]+>", "", s)
        return re.sub(r"\s+", " ", s).strip()

    for a in augs:
        a["d"] = clean(a["desc"])

    comps = []
    for c in pack["comps"]:
        e = enriched.get(c["name"], {"units": [], "traits": [], "items": [], "itemWho": ""})
        blob = c.get("opening", "") + c.get("note", "")
        comps.append({
            "key": "铲端|" + c["name"],
            "units": [u["n"] for u in e["units"]],
            "traits": [t for t in e["traits"] if t in traits_pool],
            "mc": e.get("itemWho", ""),
            "tags": [t for t, kws in TAG_RULES if any(k in blob for k in kws)],
            "cost": None,
        })
    for c in cloud:
        pre = c["name"].split("·")[0]
        tr = [p for p in [ID2NAME.get(pre, pre)] if p in traits_pool]
        mc = next((u for u in c["units"] if u["mc"]), None)
        comps.append({
            "key": "云端|" + c["name"],
            "units": [u["n"] for u in c["units"]],
            "traits": tr,
            "mc": mc["n"] if mc else "",
            "tags": [],
            "cost": mc.get("c") if mc else None,
        })

    out = {}
    for cp in comps:
        hits = []
        for a in augs:
            s, why = 0.0, []
            named = [n for n in cp["units"] if len(n) >= 2 and n in a["d"]]
            if named:
                s += 3.0
                why.append("点名 " + "、".join(named[:2]))
            tr = [t for t in cp["traits"] if len(t) >= 2 and t in a["d"]]
            if tr:
                s += 2.5
                why.append("契合 " + "、".join(tr[:2]))
            if tr and "纹章" in a["d"]:
                s += 0.5
                why.append("纹章定向")
            for tg in cp["tags"]:
                kws, label = MECH.get(tg, ([], ""))
                if kws and any(k in a["d"] for k in kws):
                    s += 1.5
                    why.append(label)
                    break
            if cp["cost"] and re.search(r"%d\s*费" % cp["cost"], a["d"]):
                s += 1.0
                why.append("%d 费契合" % cp["cost"])
            if s >= 2.0:
                hits.append({"n": a["name"], "r": a["rarity"], "s": round(s, 1),
                             "why": " · ".join(dict.fromkeys(why)),
                             "o": " / ".join(a["offered"] or [])})
        hits.sort(key=lambda z: (-z["s"], z["n"]))
        if hits:
            out[cp["key"]] = hits[:6]

    json.dump(out, open(os.path.join(DATA, "comp_augments.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    tot = sum(len(v) for v in out.values())
    print("矩阵：%d/%d 套有推荐，共 %d 条" % (len(out), len(comps), tot))
    empty = [c["key"] for c in comps if c["key"] not in out]
    if empty:
        print("无推荐:", empty)


if __name__ == "__main__":
    main()
