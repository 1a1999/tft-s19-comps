# -*- coding: utf-8 -*-
"""把快照历史算成趋势：较上一次（p）与较约 7 天前（w）的变化量。

口径：
  avp  平均名次，越小越好，所以 Δ 为负 = 变强；
  top4 前四率(%)，越大越好；
  play 出场率(%)，越大越好，反映是不是版本风口。
补丁号变了就标记 patchChanged——跨补丁比较没有意义，页面上要提示。

只有 1 天历史时输出空结果，页面显示「积累中」，绝不编造数字。
"""
import glob
import json
import os
import sys
from datetime import datetime, timedelta

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SITE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SITE, "data")
HIST = os.path.join(DATA, "history")
OUT = os.path.join(DATA, "trend.json")

WEEK_DAYS = 7


def load_hist():
    out = []
    for f in sorted(glob.glob(os.path.join(HIST, "*.json"))):
        try:
            d = json.load(open(f, encoding="utf-8"))
            d["_date"] = os.path.basename(f)[:-5]
            out.append(d)
        except Exception:
            continue
    return out


def diff(a, b):
    """b 相对 a 的变化；任一缺失返回 None。"""
    if a is None or b is None:
        return None
    try:
        return round(float(b) - float(a), 2)
    except (TypeError, ValueError):
        return None


def delta_block(old, new, date="", patch=""):
    if not old:
        return None
    d = {
        "avp": diff(old.get("avp"), new.get("avp")),
        "top4": diff(old.get("top4"), new.get("top4")),
        "play": diff(old.get("play"), new.get("play")),
        "date": date,
        "patch": patch,
    }
    if all(d[k] is None for k in ("avp", "top4", "play")):
        return None
    return d


def main():
    hist = load_hist()
    if len(hist) < 2:
        res = {"meta": {"days": len(hist),
                        "latest": hist[-1]["_date"] if hist else "",
                        "prev": "", "week": "", "patchChanged": False},
               "comps": {}, "items": {}}
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("历史 %d 天，暂无可对比数据（明天起生效）" % len(hist))
        return

    latest = hist[-1]
    prev = hist[-2]

    # 7 天前：优先取恰好 <= 7 天前的那份，没有就用最老的一份（并标注真实日期）
    try:
        target = datetime.strptime(latest["_date"], "%Y-%m-%d").date() - timedelta(days=WEEK_DAYS)
        week = None
        for h in hist[:-1]:
            if datetime.strptime(h["_date"], "%Y-%m-%d").date() <= target:
                week = h
        if week is None:
            week = hist[0] if hist[0]["_date"] != latest["_date"] else None
    except ValueError:
        week = hist[0]

    patch_changed = bool(prev.get("patch") and latest.get("patch")
                         and prev["patch"] != latest["patch"])

    res = {
        "meta": {"days": len(hist), "latest": latest["_date"],
                 "prev": prev["_date"], "week": week["_date"] if week else "",
                 "patchChanged": patch_changed, "patch": latest.get("patch", "")},
        "comps": {}, "items": {},
    }

    for name, cur in latest.get("comps", {}).items():
        blk = {}
        p = delta_block(prev.get("comps", {}).get(name), cur, prev["_date"], prev.get("patch", ""))
        if p:
            blk["p"] = p
        if week:
            w = delta_block(week.get("comps", {}).get(name), cur, week["_date"], week.get("patch", ""))
            if w:
                blk["w"] = w
        if blk:
            res["comps"][name] = blk

    for name, cur in latest.get("items", {}).items():
        old = prev.get("items", {}).get(name)
        if not old:
            continue
        blk = {"p": {"nd": diff(old.get("nd"), cur.get("nd")),
                     "a": diff(old.get("a"), cur.get("a")),
                     "g": diff(old.get("g"), cur.get("g"))}}
        if any(v is not None for v in blk["p"].values()):
            res["items"][name] = blk

    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    moved = sum(1 for v in res["comps"].values()
                if v.get("p", {}).get("avp") not in (None, 0))
    print("趋势｜历史 %d 天｜%s → %s｜名次有变动的阵容 %d 套%s"
          % (len(hist), res["meta"]["prev"], res["meta"]["latest"], moved,
             "｜⚠️ 跨补丁，仅供参考" if patch_changed else ""))


if __name__ == "__main__":
    main()
