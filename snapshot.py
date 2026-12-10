# -*- coding: utf-8 -*-
"""每天存一份快照，供趋势对比。

只存"会被拿来比较"的数字，不存整份原始数据：一天一个文件、几十 KB，
攒一年也没负担。同一天跑多次只保留最后一次（幂等），不会因为刷新
频率高而堆出一堆同日期文件。
"""
import glob
import json
import os
import sys
from datetime import datetime, timezone, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SITE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SITE, "data")
HIST = os.path.join(DATA, "history")
KEEP_DAYS = 180

CST = timezone(timedelta(hours=8))


def main():
    os.makedirs(HIST, exist_ok=True)

    comps_path = os.path.join(DATA, "cloud_comps.json")
    if not os.path.exists(comps_path):
        sys.exit("缺 cloud_comps.json，先跑 cloud_fetch.py")
    cloud = json.load(open(comps_path, encoding="utf-8"))

    snap = {
        "date": datetime.now(CST).strftime("%Y-%m-%d"),
        "taken": datetime.now(CST).isoformat(timespec="seconds"),
        "patch": cloud.get("meta", {}).get("patch", ""),
        "comps": {},
        "items": {},
    }
    for c in cloud.get("comps", []):
        snap["comps"][c["name"]] = {
            "avp": c.get("avp"), "top4": c.get("top4"), "top1": c.get("top1"),
            "play": c.get("play"), "n": c.get("n"),
        }

    ir_path = os.path.join(DATA, "item_rank.json")
    if os.path.exists(ir_path):
        ir = json.load(open(ir_path, encoding="utf-8"))
        for e in ir.get("items", []):
            snap["items"][e["n"]] = {"nd": e.get("nd"), "d": e.get("d"),
                                     "a": e.get("a"), "g": e.get("g")}

    out = os.path.join(HIST, snap["date"] + ".json")
    json.dump(snap, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    files = sorted(glob.glob(os.path.join(HIST, "*.json")))
    for old in files[:-KEEP_DAYS]:
        os.remove(old)

    print("快照 %s｜阵容 %d 套｜装备 %d 件｜累计 %d 天"
          % (snap["date"], len(snap["comps"]), len(snap["items"]), min(len(files), KEEP_DAYS)))
    if len(files) < 2:
        print("  首日快照：明天起就能算出「较昨日」的变化。7 天后有周对比。")


if __name__ == "__main__":
    main()
