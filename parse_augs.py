# -*- coding: utf-8 -*-
"""从 tftips 页面提取 Set19 强化符文结构化数据。"""
import json
import re
import os

RAW = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40/tft_site/raw"
OUT = os.path.join(RAW, "augments.json")
RARITY = {"prismatic": ("棱彩", 3), "gold": ("黄金", 2), "silver": ("白银", 1)}


def extract(text, start_tag='"aug":'):
    """扫描所有 {...} 片段（含嵌套），返回解析出的 dict 列表。"""
    out, i = [], 0
    n = len(text)
    while True:
        i = text.find(start_tag, i)
        if i < 0:
            break
        # 回退到该对象的 { 起点
        s = text.rfind("{", 0, i)
        if s < 0:
            i += 1
            continue
        depth, j, instr, esc = 0, s, False, False
        while j < n:
            ch = text[j]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    instr = False
            else:
                if ch == '"':
                    instr = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        break
            j += 1
        frag = text[s:j + 1]
        try:
            out.append(json.loads(frag))
        except Exception:
            pass
        i = j + 1
    return out


all_augs = []
for key, (cn, lv) in RARITY.items():
    p = os.path.join(RAW, key + ".html")
    txt = open(p, encoding="utf-8", errors="ignore").read().replace('\\"', '"')
    items = extract(txt)
    seen = set()
    cnt = 0
    for it in items:
        a = it.get("aug") or {}
        name, desc = a.get("name"), a.get("desc")
        if not name or desc is None:
            continue
        if name in seen:
            continue
        seen.add(name)
        cnt += 1
        links = it.get("links") or []
        table = next((l.get("url") for l in links if l.get("url", "").startswith("/tables/")), "")
        all_augs.append({
            "name": name,
            "desc": re.sub(r"\s+", " ", desc).strip(),
            "rarity": cn,
            "level": lv,
            "offered": a.get("offered") or [],
            "table": table,
            "id": a.get("id", ""),
        })
    print(f"{cn}: 解析 {cnt} 条")

json.dump(all_augs, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("合计", len(all_augs), "->", OUT)

# 检查用户点名的三条
for n in ("金蛋", "混沌召唤", "意料之中的意外"):
    hit = [x for x in all_augs if x["name"] == n]
    print(n, "->", hit[0] if hit else "未找到")
