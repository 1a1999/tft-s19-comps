# -*- coding: utf-8 -*-
"""为「装备出装」与「奖励表物品」补齐图标，合并写入 data/img.json

优先级：本地素材库（装备 > 海克斯强化 > 弈子）> tftips 原始图标（AVIF）
输出两个字典：
  items  具体物品（装备、纹章、宝箱……），键=物品名
  misc   通用图标（金币/各费弈子/锻造器/随机类），键=规范键
"""
import base64
import io
import json
import os
import re
import subprocess

from PIL import Image

BASE = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40"
ASSETS = os.path.join(BASE, "assets_s19")
SITE = os.path.join(BASE, "tft_site")
OUT = os.path.join(SITE, "data")
CACHE = os.path.join(SITE, "raw", "icons")
os.makedirs(CACHE, exist_ok=True)

ALIAS = {"K/DA纹章": "KDA纹章", "阿卡丽（K/DA）": "阿卡丽", "K/DA（阿卡丽）": "阿卡丽"}
REV_ALIAS = {"神器锻造器": "神器装备锻造器", "随机光明装备": "随机光辉装备",
             "随机基础装备": "随机装备素材"}
DIRS = ["装备", "海克斯强化", "弈子"]


def local_path(name):
    """返回 (目录, 路径)。"""
    n = ALIAS.get(name, name)
    for d in DIRS:
        p = os.path.join(ASSETS, d, n + ".png")
        if os.path.exists(p):
            return d, p
    return None, None


def enc(src, size, q=80):
    im = Image.open(io.BytesIO(src) if isinstance(src, bytes) else src).convert("RGBA")
    if im.size != size:
        im = im.resize(size, Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=4)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def remote_srcs():
    m = {}
    for f in os.listdir(os.path.join(SITE, "raw", "tables")):
        h = open(os.path.join(SITE, "raw", "tables", f), encoding="utf-8", errors="ignore").read()
        for src, alt in re.findall(r'<img src="(https://img\.tftips\.app/[^"]+)" alt="([^"]*)"', h):
            if "board-bg" in src:
                continue
            m.setdefault(alt.strip(), src)
    return m


def fetch(url, tag):
    fn = re.sub(r"[^0-9A-Za-z_.-]", "_", tag)[:60] + ".avif"
    p = os.path.join(CACHE, fn)
    if not os.path.exists(p) or os.path.getsize(p) < 200:
        subprocess.run(["curl", "-sk", "-m", "30", "-A", "Mozilla/5.0", url, "-o", p],
                       capture_output=True)
    return p if os.path.exists(p) and os.path.getsize(p) > 200 else None


def main():
    rewards = json.load(open(os.path.join(OUT, "rewards_all.json"), encoding="utf-8"))["tables"]
    comps = json.load(open(os.path.join(OUT, "comps_enriched.json"), encoding="utf-8"))
    img = json.load(open(os.path.join(OUT, "img.json"), encoding="utf-8"))

    names = set()
    for c in comps:
        for it in c.get("items", []):
            names.add(it["n"])
    for t in rewards:
        for sec in t.get("sections", []):
            for row in sec["rows"]:
                for cell in row:
                    for it in cell.get("items", []):
                        names.add(it["n"])
        for g in t.get("groups", []):
            for row in g.get("rows", []):
                names.update(row.get("u", []))
            names.update(row.get("c", []))
        for u in t.get("units", []):
            names.add(u["n"])
            if u["e"]:
                names.add(u["e"])
    names.discard("")

    # 装备映射表（云端胜率模块用到的全部装备，含纹章/专属）
    imp = os.path.join(OUT, "item_map.json")
    if os.path.exists(imp):
        im = json.load(open(imp, encoding="utf-8"))
        for rec in im.get("items", {}).values():
            if rec.get("zh"):
                names.add(rec["zh"])

    srcs = remote_srcs()
    items, misc, miss = {}, {}, []

    units_map = dict(img.get("units", {}))
    augs_map = dict(img.get("augs", {}))
    for n in sorted(names):
        d, lp = local_path(n)
        if lp:
            if d == "弈子":
                units_map[n] = enc(lp, (128, 64))
            elif d == "海克斯强化":
                augs_map[n] = enc(lp, (96, 96))
            else:
                items[n] = enc(lp, (48, 48))
            continue
        url = srcs.get(REV_ALIAS.get(n, n))
        if url:
            fp = fetch(url, n)
            if fp:
                try:
                    items[n] = enc(fp, (48, 48))
                    continue
                except Exception:
                    pass
        miss.append(n)

    # 通用图标：金币 / 各费 / 锻造器 / 随机类
    GENERIC = {"gold": "gold", "1cost": "1cost", "2cost": "2cost", "3cost": "3cost",
               "4cost": "4cost", "5cost": "5cost", "rerolls": "rerolls",
               "component": "component", "completed_item": "completed_item",
               "radiant_item": "radiant_item", "artifact_item": "artifact_item",
               "emblem": "emblem"}
    for key, alt in GENERIC.items():
        url = srcs.get(alt)
        if url:
            fp = fetch(url, "misc_" + key)
            if fp:
                try:
                    misc[key] = enc(fp, (48, 48))
                except Exception:
                    pass

    img["items"] = items
    img["misc"] = misc
    img["units"] = units_map
    img["augs"] = augs_map
    json.dump(img, open(os.path.join(OUT, "img.json"), "w", encoding="utf-8"))

    kb = sum(len(v) for d in img.values() for v in d.values()) / 1024
    print(f"物品 {len(items)} 张 / 通用 {len(misc)} 张 / 缺 {len(miss)}")
    print("缺:", miss)
    print(f"img.json 总 base64 {kb:.0f} KB")


if __name__ == "__main__":
    main()
