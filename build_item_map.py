# -*- coding: utf-8 -*-
"""构建装备 ID -> 中文名/图标 的映射表。

数据来源分三级（不可编造，任何一级未命中都留空并报警）：
  L1  人工确认表 MANUAL  —— 图像比对 + cdragon 交叉验证得出的硬结论
  L2  cdragon 官方简中   —— apiName 精确匹配（跨赛季共用 ID 的常规装备）
  L3  均未命中            —— 标 unknown，打印清单，等人工补

产物：data/item_map.json
  {
    "meta": {"built": "...", "total": 40, "resolved": 40, "missing": 0, "unmapped_assets": []},
    "items": {"DA_AdaptiveHelm": {"zh":"适应性头盔","src":"cdragon","asset":"适应性头盔.png","icon":"img/i/xxx.webp"}}
  }

用法：
    python build_item_map.py            # 用 data/_tier_raw.json
    python build_item_map.py --check    # 只校验现有映射表
"""
import json
import os
import subprocess
import sys
from datetime import datetime

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SITE)
DATA = os.path.join(SITE, "data")
ASSETS = os.path.join(BASE, "assets_s19", "装备")
REF = os.path.join(DATA, "ref_cdragon_items.json")
OUT = os.path.join(DATA, "item_map.json")
RAW = os.path.join(DATA, "_tier_raw.json")
TIER_URL = "https://api.maomitft.com/live/output/tft_s19_pbe_tier.json"

# ---------------------------------------------------------------- L1 人工确认
# 每条都经过 tftips 图标 vs 素材库图片的逐对比对（哈希距离 <0.02 或肉眼核对）
MANUAL = {
    "DA_ChaliceOfPower": "能量圣杯",          # 金杯；cdragon 光明版「济世圣杯」反证
    "DA_Bard19_UniqueItem": "巴德的旅者号角",   # 金色号角，素材库唯一巴德专属
    "DA_Hitmaker19_Emblem": "音乐制作人纹章",   # 火焰状图标，hash 0.0005
    "DA_IllBeats19_Emblem": "大触打击乐纹章",   # 绿色三叉，肉眼一致
    "DA_Pentakill19_Emblem": "五杀乐队纹章",   # 双角面具，hash 0.0011
    "DA_Renegade19_Emblem": "非主流纹章",     # 菱形，hash 0.0041
}

# 数据里的占位/脏 ID，不参与展示
DROP = {"TFT_Emblem_CHANGEME"}


def fetch_raw():
    if os.path.exists(RAW) and os.path.getsize(RAW) > 10000:
        return True
    print("下载 tier 数据…")
    r = subprocess.run(["curl", "-sk", "--max-time", "40", TIER_URL, "-o", RAW],
                       capture_output=True, text=True)
    ok = os.path.exists(RAW) and os.path.getsize(RAW) > 10000
    if not ok:
        print("下载失败", r.returncode, r.stderr[:150])
    return ok


def collect_ids():
    t = json.load(open(RAW, encoding="utf-8"))
    ids, seen = {}, 0
    for c in t:
        for u in c.get("units", []):
            for k, v in (u.get("items") or {}).items():
                seen += 1
                ids.setdefault(k, {"n_use": 0})
                ids[k]["n_use"] += 1
    return ids, seen


def main():
    check_only = "--check" in sys.argv

    ref = json.load(open(REF, encoding="utf-8")) if os.path.exists(REF) else {}
    print("cdragon 引用表 %d 条" % len(ref))

    assets = {os.path.splitext(f)[0] for f in os.listdir(ASSETS)} if os.path.isdir(ASSETS) else set()
    print("素材库装备 %d 个" % len(assets))

    icons = {}
    ip = os.path.join(DATA, "img_paths.json")
    if os.path.exists(ip):
        icons = json.load(open(ip, encoding="utf-8")).get("items", {})

    if check_only:
        if not os.path.exists(OUT):
            print("没有已生成的映射表")
            return
        m = json.load(open(OUT, encoding="utf-8"))
        bad = [k for k, v in m["items"].items() if not v.get("zh")]
        print("映射表 %d 条，未解析 %d 条：%s" % (len(m["items"]), len(bad), bad[:10]))
        return

    if not fetch_raw():
        sys.exit(1)

    ids, n_use = collect_ids()
    print("tier 数据中装备 ID %d 个（引用 %d 次）\n" % (len(ids), n_use))

    out, missing, no_asset = {}, [], []
    for i in sorted(ids):
        if i in DROP:
            continue
        zh, src = None, None
        if i in MANUAL:
            zh, src = MANUAL[i], "manual"
        elif i in ref:
            zh, src = ref[i], "cdragon"

        rec = {"zh": zh, "src": src}
        if zh:
            has = zh in assets
            rec["asset"] = zh + ".png" if has else ""
            rec["icon"] = icons.get(zh, "")
            if not has:
                no_asset.append((i, zh))
        else:
            missing.append(i)
        out[i] = rec

    # 人工表里有、但本次数据没出现的条目：预收录，赛季内出现即生效
    for i, zh in MANUAL.items():
        if i not in out:
            has = zh in assets
            out[i] = {"zh": zh, "src": "manual", "reserved": True,
                      "asset": zh + ".png" if has else "",
                      "icon": icons.get(zh, "")}
            print("  预收录 %s -> %s（本次榜单未出现）" % (i, zh))

    res = {
        "meta": {
            "built": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "total": len(out),
            "resolved": sum(1 for v in out.values() if v.get("zh")),
            "missing": len(missing),
            "no_asset": [{"id": a, "zh": b} for a, b in no_asset],
            "source": "tftips 图标 × 素材库图像比对 + cdragon 官方简中",
        },
        "items": out,
    }
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    m = res["meta"]
    print("=" * 56)
    print("映射表 %d 条：解析 %d / 未解析 %d" % (m["total"], m["resolved"], m["missing"]))
    if missing:
        print("\n! 未解析（需人工确认，勿猜）：")
        for i in missing:
            print("   ", i)
    if no_asset:
        print("\n! 中文名已解析但素材库无图：")
        for a, b in no_asset:
            print("   ", a, "->", b)
    print("\n-> %s (%.1f KB)" % (os.path.basename(OUT), os.path.getsize(OUT) / 1024))


if __name__ == "__main__":
    main()
