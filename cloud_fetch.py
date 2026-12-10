# -*- coding: utf-8 -*-
"""抓 maomitft 的云顶 S19 实排梯队，落盘 data/cloud_comps.json。

数据源（api 子域直连，必须 -sk）：
  tft_s19_pbe_tier.json    12 套阵容 + 逐弈子明细
  tft_s19_pbe_status.json  补丁号 / 采集时间

档位按 AVP 重算（源站 tier 字段恒为 T2，不可信）：
  ≤3.5 T0 / ≤4.3 T1 / ≤4.5 T2 / 其余 T3
"""
import json
import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SITE)
DATA = os.path.join(SITE, "data")
API = "https://api.maomitft.com/live/output/"


def fetch(name):
    url = API + name
    r = subprocess.run(["curl", "-sk", "--max-time", "30", url],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        sys.exit("抓取失败: %s" % url)
    return json.loads(r.stdout.decode("utf-8"))


def tier_of(avp):
    if avp <= 3.5:
        return "T0"
    if avp <= 4.3:
        return "T1"
    if avp <= 4.5:
        return "T2"
    return "T3"


def main():
    tier = fetch("tft_s19_pbe_tier.json")
    st = fetch("tft_s19_pbe_status.json")

    out = []
    for x in tier:
        units = []
        for u in x.get("units", []):
            # 逐弈子的装备胜率明细（英文 ID，由 build_site 翻成中文）
            eq = []
            for api, v in (u.get("items") or {}).items():
                if not isinstance(v, dict):
                    continue
                eq.append({
                    "i": api,
                    "p": round(v.get("play_rate", 0) * 100, 1),      # 出场率 %
                    "a": round(v.get("avg_rank", 0), 2),             # 带它时的平均名次
                    "d": round(v.get("delta", 0), 2),                # 名次增量（负数更好）
                    "nd": round(v.get("necessity", 0), 2),           # 必要性
                })
            eq.sort(key=lambda z: -z["p"])
            units.append({
                "n": u["name"],
                "c": u.get("cost"),
                "f": round(u.get("freq", 0) * 100),        # 出现率 %
                "t": u.get("avg_tier"),                    # 平均星级
                "i": u.get("avg_items"),                   # 平均装备数
                "mc": bool(u.get("is_mc")),
                "3s": bool(u.get("needs_3star")),
                "st": u.get("stability"),
                "tr": len(u.get("traits") or []),
                "eq": eq,
            })
        # 主C排前面，其次按出现率
        units.sort(key=lambda z: (not z["mc"], -z["f"]))

        out.append({
            "name": x["name"],
            "tier": tier_of(x["avgRank"]),
            "avp": round(x["avgRank"], 2),
            "top4": round(x["top4Rate"] * 100, 1),
            "top1": round(x["top1Rate"] * 100, 1),
            "play": round(x["playRate"] * 100, 2),
            "n": x["count"],
            "adj": round(x["sampleAdjustedAvgRank"], 2),
            "conf": round(x.get("sampleConfidence", 0) * 100),
            "units": units,
            "items": len(x.get("units", [])),
        })

    order = {"T0": 0, "T1": 1, "T2": 2, "T3": 3}
    out.sort(key=lambda z: (order[z["tier"]], z["avp"]))

    meta = {
        "patch": st.get("patch_filter", ""),
        "collected": st.get("last_collect_at", ""),
        "source": "maomitft / Riot 官方 API",
        "scope": "云顶之弈 PC 端排位（钻石 I+）",
    }
    json.dump({"meta": meta, "comps": out},
              open(os.path.join(DATA, "cloud_comps.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print("云端 %d 套 → cloud_comps.json（补丁 %s，采集 %s）"
          % (len(out), meta["patch"], meta["collected"][:16]))
    for c in out:
        print("  %-3s %-22s AVP %.2f  前四 %4.1f%%  出场 %5.2f%%  %5d 场  主C %s"
              % (c["tier"], c["name"], c["avp"], c["top4"], c["play"], c["n"],
                 next((u["n"] for u in c["units"] if u["mc"]), "—")))


if __name__ == "__main__":
    main()
