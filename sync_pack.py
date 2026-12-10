# -*- coding: utf-8 -*-
"""把技能包里的 decision-pack.json 同步进仓库（data/jcc_pack.json）。

为什么需要这一步：
  铲端 9 套阵容的数据源是 `~/.workbuddy/skills/tft-coach/decision-pack.json`，
  它由「金铲铲版本库每日刷新」那个定时任务每天改写。但这个文件在项目目录之外，
  云端构建拿不到，所以仓库里存了一份副本。

  如果不同步，就会出现「技能包已经更新、网站还是旧数据」的假更新。
  所以每次构建前先同步：本机有源文件就拿源文件覆盖副本，没有就沿用副本。

用法：
    python sync_pack.py
"""
import json
import os
import shutil
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

SITE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(SITE, "data", "jcc_pack.json")
SRC_CANDIDATES = [
    os.path.expanduser("~/.workbuddy/skills/tft-coach/decision-pack.json"),
    r"C:/Users/Administrator/.workbuddy/skills/tft-coach/decision-pack.json",
]


def main():
    src = next((p for p in SRC_CANDIDATES if os.path.exists(p)), None)
    if not src:
        print("未找到技能包源文件，沿用仓库内副本（云端构建就是这种情况）")
        return

    try:
        new = json.load(open(src, encoding="utf-8"))
    except Exception as e:
        print("技能包读取失败（%s），沿用仓库内副本" % e)
        return

    comps = (new.get("clients", {}).get("jcc", {}) or {}).get("comps", [])
    if not comps:
        print("技能包里没有铲端阵容（可能正在被改写），沿用仓库内副本，避免把站点改空")
        return

    old_names = set()
    if os.path.exists(DST):
        try:
            old = json.load(open(DST, encoding="utf-8"))
            old_names = {c.get("name") for c in
                         (old.get("clients", {}).get("jcc", {}) or {}).get("comps", [])}
        except Exception:
            pass

    shutil.copyfile(src, DST)
    now_names = {c.get("name") for c in comps}
    added, gone = now_names - old_names, old_names - now_names
    print("已同步技能包 → data/jcc_pack.json｜铲端 %d 套" % len(comps))
    if old_names:
        if added:
            print("  新增阵容：%s" % "、".join(sorted(x for x in added if x)))
        if gone:
            print("  移除阵容：%s" % "、".join(sorted(x for x in gone if x)))
        if not added and not gone:
            print("  阵容名单无变化（数值可能已更新）")


if __name__ == "__main__":
    main()
