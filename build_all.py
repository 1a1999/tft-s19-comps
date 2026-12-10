# -*- coding: utf-8 -*-
"""一键跑完整条构建链：云顶数据 → 映射 → 图标 → 排行 → 页面 → 出包。

日常更新只用跑这一个脚本（或让自动化任务调它）。各步骤都可单独跑，
这里只是保证顺序正确：装备表依赖映射表，排行依赖云顶数据，页面依赖前两者。

用法：
    python build_all.py                  # 本机全量，出干净包
    python build_all.py 域名.com          # 顺带把 canonical / sitemap / og 补成正式域名
    python build_all.py --ci             # 云端构建：不碰本地素材库，只用仓库内文件

--ci 与普通模式的区别只有一处：图标采集与装备映射需要 503MB 的本地素材库
（../assets_s19），云端没有。所以 --ci 会跳过这两步，直接用仓库里已固化的
data/img.json 与 data/item_map.json。其余步骤完全一致，产物也一致。
"""
import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    # 行缓冲：子进程的输出要立刻插在对应标题下面，否则云端日志会顺序错乱
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SITE)
ASSETS = os.path.join(BASE, "assets_s19")

ARGS = [a for a in sys.argv[1:] if not a.startswith("-")]
FLAGS = {a for a in sys.argv[1:] if a.startswith("-")}
CI = "--ci" in FLAGS
HAS_ASSETS = os.path.isdir(ASSETS)

# (脚本, 是否允许失败继续, 说明, 是否依赖本地素材库)
# 抓取类脚本网络抖动时不该把整条链打断，但会让页面停在上一版数据上，所以失败要显式提示。
STEPS = [
    ("sync_pack.py", False, "同步技能包 → data/jcc_pack.json", False),
    ("cloud_fetch.py", False, "抓云顶实排数据", False),
    ("build_item_map.py", False, "解析装备 ID → 中文", True),
    ("icon_fetch.py", True, "补齐图标", True),
    ("split_images.py", False, "拆分图标到 dist/img", False),
    ("item_rank.py", False, "聚合装备排行", False),
    ("snapshot.py", False, "存今日快照（趋势用）", False),
    ("trend.py", False, "算较昨日/上周变化", False),
    ("build_site.py", False, "生成 index.html", False),
    ("build_pages.py", False, "生成阵容详情页 + sitemap", False),
]


def run(script, optional, desc):
    print("\n=== %s（%s） ===" % (desc, script))
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SITE, script)],
                       cwd=SITE)
    if r.returncode != 0:
        if optional:
            print("⚠️ %s 失败，跳过（页面沿用上一版）" % script)
            return True
        print("✗ %s 失败，构建中止" % script)
        return False
    return True


def check_unmapped():
    """报告新增装备里没有中文名的那几条，避免补丁更新后静默显示英文 ID。"""
    import json
    try:
        raw = json.load(open(os.path.join(SITE, "data", "_tier_raw.json"), encoding="utf-8"))
        mp = json.load(open(os.path.join(SITE, "data", "item_map.json"), encoding="utf-8"))
    except Exception:
        return
    known = mp.get("items", {})
    seen, miss = set(), set()
    for comp in raw.get("comps", []) if isinstance(raw, dict) else []:
        for u in comp.get("units", []) or []:
            for iid in (u.get("items") or {}):
                seen.add(iid)
    for iid in seen:
        if iid not in known or not known[iid].get("zh"):
            miss.add(iid)
    if miss:
        print("\n⚠️ 有 %d 个装备 ID 还没有中文名（需要人工确认，见 装备映射表.md）：" % len(miss))
        for i in sorted(miss)[:10]:
            print("   -", i)
        print("   页面会临时显示原始 ID，不影响其它内容。")


def main():
    domain = ""
    # 优先级：命令行 > 环境变量 SITE_DOMAIN（云端用仓库变量传入）> data/site.json 里的原值
    if ARGS:
        domain = ARGS[0].strip().lower().replace("https://", "").replace("http://", "").strip("/")
    elif os.environ.get("SITE_DOMAIN", "").strip():
        domain = os.environ["SITE_DOMAIN"].strip().lower()
        domain = domain.replace("https://", "").replace("http://", "").strip("/")

    if domain:
        # 先落域名，build_pages 才能写出 canonical 与完整 sitemap
        site_json = os.path.join(SITE, "data", "site.json")
        with open(site_json, "w", encoding="utf-8") as f:
            f.write('{\n "base": "https://%s"\n}\n' % domain)
        print("域名已写入 data/site.json：https://%s" % domain)

    if CI and not HAS_ASSETS:
        print("云端模式：未找到本地素材库，跳过依赖它的步骤，改用仓库内已固化数据。")

    for script, optional, desc, needs_assets in STEPS:
        if needs_assets and CI and not HAS_ASSETS:
            print("\n=== %s（%s）===" % (desc, script))
            print("↷ 云端无素材库，跳过；沿用 data/ 内已固化的上一版结果")
            continue
        if not run(script, optional, desc):
            sys.exit(1)

    check_unmapped()

    print("\n=== 出包（deploy_prep.py） ===")
    args = [sys.executable, "-X", "utf8", os.path.join(SITE, "deploy_prep.py")]
    if domain:
        args.append(domain)
    r = subprocess.run(args, cwd=SITE)
    if r.returncode != 0:
        sys.exit(1)
    print("\n完成。本机上传 deploy.zip 即可；云端由 workflow 自动发布 dist/。")


if __name__ == "__main__":
    main()
