# -*- coding: utf-8 -*-
"""为阵容补「主C出装」字段。

数据源 = tft-coach/SKILL.md「逐套核心」里的出装口径（攻略站简称），
每个简称都映射到 assets_s19/装备 的正式名，逐条校验存在性后写入。
"""
import json
import os
import re

BASE = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40"
SKILL = r"C:/Users/Administrator/.workbuddy/skills/tft-coach/SKILL.md"
ASSETS = os.path.join(BASE, "assets_s19", "装备")
OUT = os.path.join(BASE, "tft_site", "data", "comps_enriched.json")

HAVE = {f[:-4] for f in os.listdir(ASSETS) if f.endswith(".png")}

# 俗称 -> 素材库正式名（逐条已核对，反曲弓/无用大棒等散件不在此列）
ITEM_ALIAS = {
    "大帽": "灭世者的死亡之帽",
    "蓝BUFF": "蓝霸符",
    "蓝buf": "蓝霸符",
    "大天使": "大天使之杖",
    "青龙刀": "朔极之矛",
    "适应性头盔": "适应性头盔",
    "鬼书": "莫雷洛秘典",
    "虚空之杖": "虚空之杖",
    "法爆": "珠光护手",
    "强袭者链枷": "强袭者的链枷",
    "强袭者的链枷": "强袭者的链枷",
    "无尽": "无尽之刃",
    "无尽之刃": "无尽之刃",
    "正义之手": "正义之手",
    "海妖杀手": "海妖之怒",
    "轻语": "最后的轻语",
    "羊刀": "鬼索的狂暴之刃",
    "夜刃": "夜之锋刃",
    "死亡之刃": "死亡之刃",
    "饮血剑": "饮血剑",
    "泰坦": "泰坦的坚决",
    "窃贼手套": "窃贼手套",
    "偷偷": "窃贼手套",
}


def parse_skill(path):
    """解析 SKILL.md「逐套核心」段：- **合奏娑娜**：... — 娑娜 大帽/蓝BUFF/大天使"""
    txt = open(path, encoding="utf-8").read()
    seg = txt.split("### 逐套核心", 1)[-1].split("\n###", 1)[0]
    out = {}
    for line in seg.splitlines():
        m = re.match(r"-\s*\*\*(.+?)\*\*[:：](.*)", line.strip())
        if not m:
            continue
        title, rest = m.group(1).strip(), m.group(2)
        if "—" in rest:
            carry = rest.split("—", 1)[1].strip()
        elif "-" in rest:
            carry = rest.split("-", 1)[1].strip()
        else:
            continue
        mm = re.search(r"([\u4e00-\u9fa5A-Za-z·]+)\s+([^\s—]+(?:/[^\s—]+)+)", carry)
        if not mm:
            continue
        key = title.replace(" ", "")
        out[key] = {"who": mm.group(1), "items": [x for x in mm.group(2).split("/") if x]}
    return out


def norm(name, items):
    res = []
    for x in items:
        n = ITEM_ALIAS.get(x, x)
        if n in HAVE and n not in res:
            res.append(n)
    return res


# 站点阵容名（· 前的部分）-> SKILL.md「逐套核心」里的条目名
SKILL_KEY = {
    "合奏": "合奏娑娜",
    "古典乐": "古典乐",
    "高能流行": "高能流行",
    "心之钢": "心之钢",
    "舞者": "舞者",
    "天才": "天才",
    "摇滚射手": "摇滚恶魔",
    "K/DA": None,          # 需要按后缀细分，见下
    "护卫": "护卫贾克斯",
    "五杀乐队": "五杀乐队",
    "大触打击乐": "大触打击乐",
}
SKILL_KEY_SUB = {"奇亚娜": "K/DA奇亚娜", "萨勒芬妮": "K/DA萨勒芬妮"}


def main():
    skill = parse_skill(SKILL)
    comps = json.load(open(OUT, encoding="utf-8"))
    report, missing = [], []
    for c in comps:
        base = c["name"].split("·")[0]
        key = SKILL_KEY.get(base)
        if base == "K/DA":
            tail = c["name"].split("·")[1] if "·" in c["name"] else ""
            key = next((v for k, v in SKILL_KEY_SUB.items() if k in tail), None)
        if key is None or key not in skill:
            c["items"] = []
            missing.append(c["name"])
            continue
        s = skill[key]
        got = norm(s["who"], s["items"])
        c["items"] = [{"n": n} for n in got]
        c["itemWho"] = s["who"]
        report.append((c["name"], s["who"], got, len(s["items"]) - len(got)))

    json.dump(comps, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print(f"{'阵容':<24}{'主C':<10}出装")
    for nm, who, got, lost in report:
        flag = f"  ⚠丢{lost}" if lost else ""
        print(f"{nm[:23]:<24}{who:<10}{'/'.join(got)}{flag}")
    print("\n未收录出装口径的阵容:", missing)


if __name__ == "__main__":
    main()
