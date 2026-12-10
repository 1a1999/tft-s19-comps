# -*- coding: utf-8 -*-
"""从 cdragon 中文数据抽取装备 apiName -> 中文名，缓存成轻量引用表。
cdragon 数据较大（24MB），只在首次/手动刷新时下载；产物 <100KB 供 build_item_map 使用。
用法：
    python ref_cdragon.py            # 下载并刷新缓存
    python ref_cdragon.py --cached   # 只用已有缓存（不联网）
"""
import json
import os
import subprocess
import sys

SITE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SITE, "data")
CACHE = os.path.join(DATA, "ref_cdragon_items.json")
RAW = os.path.join(DATA, "_cdragon_zh_cn.json")
URL = "https://raw.communitydragon.org/latest/cdragon/tft/zh_cn.json"


def download():
    print("下载 cdragon 中文数据…")
    r = subprocess.run(["curl", "-sk", "--max-time", "120", URL, "-o", RAW],
                       capture_output=True, text=True)
    if not os.path.exists(RAW) or os.path.getsize(RAW) < 1_000_000:
        print("下载失败", r.returncode, r.stderr[:200])
        return False
    print("  %.1f MB" % (os.path.getsize(RAW) / 1024 / 1024))
    return True


def build():
    d = json.load(open(RAW, encoding="utf-8"))
    items = d.get("items", [])
    out = {}
    for x in items:
        api = x.get("apiName") or ""
        name = x.get("name") or ""
        if not api or not name:
            continue
        # 只保留 TFT 装备类，排除英雄/强化/羁绊等
        if not (api.startswith("DA_") or api.startswith("TFT_Item_")
                or api.startswith("TFT5_Item_") or api.startswith("TFT4_Item_")):
            continue
        if x.get("isAugment"):
            continue
        out[api] = name
    json.dump(out, open(CACHE, "w", encoding="utf-8"),
              ensure_ascii=False, indent=0, sort_keys=True)
    print("缓存 %d 条装备名 -> %s (%.1f KB)" %
          (len(out), os.path.basename(CACHE), os.path.getsize(CACHE) / 1024))


if __name__ == "__main__":
    os.makedirs(DATA, exist_ok=True)
    if "--cached" not in sys.argv:
        if not download():
            if not os.path.exists(RAW):
                sys.exit(1)
    if os.path.exists(RAW):
        build()
    else:
        print("无原始数据，跳过")
