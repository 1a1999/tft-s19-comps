# -*- coding: utf-8 -*-
"""解析 tftips 全部 24 张奖励表 -> data/rewards_all.json（按 h2 分节）

表结构：
  sections: [{label, head, rows}]，row = [{text, items:[{n,q,i}]}]
其余两种非表格形态：
  units  英雄候选（弈子 + 对应纹章）
  tours  棱彩巡演（羁绊 -> 符文 -> 英雄/散件）
"""
import hashlib
import html as H
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TBL = os.path.join(HERE, "raw", "tables")
OUT = os.path.join(HERE, "data", "rewards_all.json")

CELL = re.compile(
    r'<div class="flex w-22 flex-col items-center gap-0\.5">(.*?)(?=<div class="flex w-22 flex-col|</td>)',
    re.S,
)

NAME_FIX = {
    "随机光辉装备": "随机光明装备",
    "随机装备素材": "随机基础装备",
    "神器装备锻造器": "神器锻造器",
}


def plain(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", H.unescape(s)).strip()


def fix(n):
    n = NAME_FIX.get(n, n)
    return re.sub(r"\s*×\s*\d+\s*$", "", n).strip()


def items_in(cell):
    out = []
    for c in CELL.findall(cell):
        m = re.search(r'title="([^"]+)" class="w-full whitespace-normal', c)
        if not m:
            continue
        q = re.search(r'font-bold leading-none">×(\d+)<', c)
        ic = re.search(r'<img[^>]+alt="([^"]*)"', c)
        out.append({"n": fix(m.group(1)), "q": int(q.group(1)) if q else 1,
                    "i": (ic.group(1) if ic else m.group(1)).strip()})
    return out


def parse_table(tbl_html):
    head, rows = [], []
    for tr in re.findall(r"<tr[^>]*>.*?</tr>", tbl_html, re.S):
        ths = re.findall(r"<th[^>]*>.*?</th>", tr, re.S)
        rowlabels = [t for t in ths if 'scope="row"' in t]
        cols = [t for t in ths if 'scope="row"' not in t]
        if cols and not rowlabels:
            head = [plain(t) for t in cols]
            continue
        cells = [{"text": plain(t), "items": items_in(t)} for t in rowlabels]
        for td in re.findall(r"<td[^>]*>.*?</td>", tr, re.S):
            items = items_in(td)
            cells.append({"text": plain(td) if not items else "", "items": items})
        if any(c["text"] or c["items"] for c in cells):
            rows.append(cells)
    return head, rows


def sections_of(html_):
    """按 <h2> 切节，节内可能有多张表。"""
    parts = re.split(r"<h[23][^>]*>(.*?)</h[23]>", html_, flags=re.S)
    # parts[0] 是 h2 之前的正文（可能含表）
    blocks = []
    if parts[0].strip():
        blocks.append(("", parts[0]))
    for i in range(1, len(parts) - 1, 2):
        blocks.append((plain(parts[i]), parts[i + 1]))

    secs = []
    for label, body in blocks:
        # 到下一个 section 容器为止，避免把页脚的东西吃进来
        body = re.split(r'<h2|class="grid-col grid-rule grid-card', body)[0] if not re.search(r"<table", body) else body
        tables = re.findall(r"<table[^>]*>.*?</table>", body, re.S)
        if not tables:
            continue
        for k, tb in enumerate(tables):
            head, rows = parse_table(tb)
            if not rows and not head:
                continue
            lab = label
            if len(tables) > 1 and label:
                lab = f"{label} · 表{k + 1}"
            secs.append({"label": lab, "head": head, "rows": rows})
    return secs


def parse_units(html_):
    imgs = re.findall(r'<img src="([^"]+)" alt="([^"]*)"[^>]*class="([^"]*)"', html_)
    seq = []
    for src, alt, cls in imgs:
        if not alt:
            continue
        if "/champ/" in src or "rounded-full" in cls:
            seq.append(("u", alt))
        elif "/item/" in src or "border-item" in cls:
            seq.append(("e", alt))
    out, last = [], None
    for kind, name in seq:
        if kind == "u":
            last = {"n": name, "e": ""}
            out.append(last)
        elif last is not None and not last["e"]:
            last["e"] = name
    return out


def parse_tours(html_):
    secs = re.split(r'<h2[^>]*>.*?<span class="truncate">([^<]+)</span>', html_, flags=re.S)
    groups = []
    for i in range(1, len(secs) - 1, 2):
        trait, body = secs[i].strip(), secs[i + 1].split("<h2")[0]
        rows = []
        for li in re.findall(r"<li[^>]*>.*?</li>", body, re.S):
            aug = re.search(r'alt="(棱彩巡演[^"]*)"', li)
            champs = [a for s, a in re.findall(r'<img src="([^"]+)" alt="([^"]*)"', li) if "/champ/" in s]
            comps = [a for s, a in re.findall(r'<img src="([^"]+)" alt="([^"]*)"', li) if "/item/" in s]
            if aug:
                rows.append({"aug": aug.group(1), "u": champs[:3], "c": comps[:3]})
        if rows:
            groups.append({"label": trait, "rows": rows})
    return groups


META = re.compile(r'<meta name="description" content="([^"]*)"')
H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
UNITS_PAGES = {"backline-blueprint", "frontline-foundation", "missed-connections"}

# 概率表完全相同的页面（只是对应符文的描述不同）
SAME_AS = {"booster-pack-plus": "booster-pack", "booster-pack-plus-plus": "booster-pack",
           "reunion-show-ii": "reunion-show"}


def sig(t):
    return hashlib.md5(json.dumps(t.get("sections") or t.get("units") or t.get("groups") or [],
                                  ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]


def main():
    tables = []
    for f in sorted(os.listdir(TBL)):
        if not f.endswith(".html"):
            continue
        slug = f[:-5]
        h = open(os.path.join(TBL, f), encoding="utf-8", errors="ignore").read()
        m1, m2 = H1.search(h), META.search(h)
        e = {"slug": slug, "t": plain(m1.group(1)) if m1 else slug,
             "d": H.unescape(m2.group(1)) if m2 else ""}
        if slug == "prismatic-tours":
            e["type"], e["groups"] = "tours", parse_tours(h)
        elif slug in UNITS_PAGES:
            e["type"], e["units"] = "units", parse_units(h)
        else:
            e["type"], e["sections"] = "sections", sections_of(h)
        if slug in SAME_AS:
            e["sameAs"] = SAME_AS[slug]
        tables.append(e)

    # 去重标记：与 sameAs 目标内容一致则保留结构但标注
    by = {t["slug"]: t for t in tables}
    for t in tables:
        s = t.get("sameAs")
        if s and s in by:
            t["dup"] = sig(t) == sig(by[s])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({"tables": tables}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    tot_rows = 0
    for t in tables:
        if t["type"] == "sections":
            n = sum(len(s["rows"]) for s in t["sections"])
            labs = "/".join(s["label"] for s in t["sections"] if s["label"])[:46]
            tot_rows += n
            print(f"sections {t['slug']:<26}{t['t'][:14]:<16} 节{len(t['sections']):<3} 行{n:<4} {labs}")
        elif t["type"] == "units":
            print(f"units    {t['slug']:<26}{t['t'][:14]:<16} {len(t['units'])}")
        else:
            print(f"tours    {t['slug']:<26}{t['t'][:14]:<16} {len(t['groups'])} 组")
    print("表格总行数", tot_rows)


if __name__ == "__main__":
    main()
