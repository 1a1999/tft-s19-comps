# -*- coding: utf-8 -*-
"""把每套阵容生成一个独立静态页（可被搜索引擎收录），并产出
comps/index.html 列表页、sitemap.xml、robots.txt。

依赖 build_site.py 产出的 data/site_data.json（与首页同一份数据，
保证两处数字完全一致）。图标路径统一加 ../ 前缀，因为页面在 /comps/ 下。
"""
import html as H
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SITE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(SITE, "data")
DIST = os.path.join(SITE, "dist")
OUTDIR = os.path.join(DIST, "comps")

from slugs import slug_for  # noqa: E402

TIER_ORDER = {"T0": 0, "T0.5": 1, "T1": 2, "T2": 3, "T3": 4}

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#0a0c11;--card:#13171f;--card2:#1a2029;--line:#242b38;--text:#e9ecf2;
--dim:#8b94a6;--dim2:#5d6577;--t0:#ff4757;--t05:#ffa726;--t1:#4aa3f0;--t2:#7b8494;
--prism:#c99bff;--good:#7fd1a0;--bad:#ff7b8a}
body{background:var(--bg);color:var(--text);font:400 15px/1.65 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--prism);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:880px;margin:0 auto;padding:0 20px 72px}
.crumb{font-size:12.5px;color:var(--dim2);padding:22px 0 0}
.crumb a{color:var(--dim)}
h1{font-size:26px;font-weight:600;letter-spacing:-.01em;margin:10px 0 6px;line-height:1.35}
.badges{display:flex;gap:7px;align-items:center;flex-wrap:wrap;margin-bottom:14px}
.badge{font-size:11.5px;padding:2px 8px;border-radius:5px;border:1px solid var(--line);color:var(--dim)}
.badge.t0{color:var(--t0);border-color:rgba(255,71,87,.35);background:rgba(255,71,87,.1);font-weight:600}
.badge.t05{color:var(--t05);border-color:rgba(255,167,38,.35);background:rgba(255,167,38,.1);font-weight:600}
.badge.t1{color:var(--t1);border-color:rgba(74,163,240,.35);background:rgba(74,163,240,.1);font-weight:600}
.badge.pc{color:#8fb8e8;border-color:rgba(74,163,240,.3)}
.badge.jcc{color:#7fd1a0;border-color:rgba(46,204,113,.3)}
.lead{color:var(--dim);font-size:13.5px;margin-bottom:18px}
.mrow{display:flex;gap:8px;flex-wrap:wrap;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin-bottom:10px}
.kv{font-size:11.5px;color:var(--dim2);display:flex;gap:5px;align-items:baseline}
.kv b{font-size:14px;color:var(--text);font-weight:600;font-variant-numeric:tabular-nums}
.tr{font-size:11.5px;font-weight:600;font-variant-numeric:tabular-nums}
.tr.g{color:var(--good)}.tr.b{color:var(--bad)}.tr.n{color:var(--dim2);font-weight:400}
.note{font-size:12px;color:var(--dim2);margin-bottom:26px;line-height:1.6}
.note b{color:var(--dim)}
h2{font-size:15px;font-weight:600;margin:0 0 11px;display:flex;align-items:baseline;gap:8px}
h2 em{font-style:normal;font-size:11.5px;font-weight:400;color:var(--dim2)}
section{margin-bottom:26px}
.units{display:flex;gap:9px;flex-wrap:wrap}
.u{width:66px;text-align:center}
.u img{width:46px;height:46px;border-radius:9px;background:var(--card2);object-fit:cover;display:block;margin:0 auto 4px}
.u .ph{display:flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:9px;background:var(--card2);border:1px solid var(--line);color:var(--dim2);font-size:16px;margin:0 auto 4px}
.u .n{font-size:11.5px;color:var(--dim);display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.u .c{font-size:10.5px;color:var(--dim2);display:block}
.u.mc img{box-shadow:0 0 0 2px var(--t05);border-radius:9px}
.u.mc .n{color:var(--text);font-weight:600}
.traits{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:14px}
.trait{font-size:11.5px;padding:2px 8px;border-radius:5px;background:var(--card2);color:var(--dim)}
table{width:100%;border-collapse:collapse;font-size:12.5px}
th,td{text-align:left;padding:8px 9px;border-bottom:1px solid var(--line);vertical-align:middle}
th{font-weight:500;color:var(--dim2);font-size:11.5px;white-space:nowrap}
th.num,td.num{text-align:right;font-variant-numeric:tabular-nums}
.it{display:flex;align-items:center;gap:7px}
.it img{width:24px;height:24px;border-radius:4px;background:var(--card2);object-fit:cover;flex:none}
.it span{white-space:nowrap}
.chips{display:flex;gap:7px;flex-wrap:wrap}
.chip{display:flex;align-items:center;gap:6px;font-size:12px;padding:5px 10px;border-radius:8px;background:var(--card);border:1px solid var(--line);color:var(--dim)}
.chip img{width:20px;height:20px;border-radius:3px;object-fit:cover}
.recs{display:flex;flex-direction:column;gap:1px;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden}
.rec{display:flex;gap:9px;align-items:center;padding:9px 12px;border-bottom:1px solid var(--line);font-size:12.5px}
.rec:last-child{border-bottom:0}
.rec img{width:22px;height:22px;border-radius:4px;flex:none;object-fit:cover}
.rec .rn{color:var(--text);white-space:nowrap}
.rec .rw{color:var(--dim2);font-size:11.5px;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rec .ro{color:var(--dim2);font-size:11px;white-space:nowrap}
.steps{display:flex;flex-direction:column;gap:9px}
.step{display:flex;gap:10px;align-items:flex-start;font-size:13px;color:var(--dim)}
.tag{flex:none;font-size:11px;font-weight:600;color:var(--prism);background:rgba(201,155,255,.1);border:1px solid rgba(201,155,255,.2);padding:1px 7px;border-radius:5px;margin-top:2px}
.step p{color:var(--text);font-size:13px;line-height:1.6}
.code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:var(--dim);background:var(--card2);border:1px solid var(--line);border-radius:10px;padding:11px 13px;word-break:break-all;line-height:1.7}
.rel{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px}
.rel a{display:flex;gap:8px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:9px 11px;font-size:12.5px;color:var(--text)}
.rel a:hover{border-color:#333c4b;text-decoration:none}
.rel .t{font-size:10.5px;font-weight:700;color:var(--t2);flex:none}
.rel .t0{color:var(--t0)}.rel .t05{color:var(--t05)}.rel .t1{color:var(--t1)}
.rel .mv{margin-left:auto;font-size:11px;color:var(--dim2);font-variant-numeric:tabular-nums}
footer{border-top:1px solid var(--line);margin-top:34px;padding-top:16px;font-size:11.5px;color:var(--dim2);line-height:1.8}
footer b{color:var(--dim)}
@media(max-width:560px){h1{font-size:21px}.wrap{padding:0 14px 56px}th,td{padding:7px 6px}.rec .rw{display:none}}
"""


def esc(s):
    return H.escape(str(s if s is not None else ""), quote=True)


def img(path):
    """站内图标路径 → 详情页用的相对路径。"""
    if not path:
        return ""
    return "../" + path.lstrip("./")


def fmt(v, nd=2):
    if v is None:
        return "—"
    try:
        return ("%." + str(nd) + "f") % float(v)
    except (TypeError, ValueError):
        return "—"


def sgn(v, nd=2):
    if v is None:
        return "—"
    try:
        v = float(v)
    except (TypeError, ValueError):
        return "—"
    if abs(v) < 0.005:
        return "0"
    return ("+" if v > 0 else "") + ("%." + str(nd) + "f") % v


def trend_html(blk, field, better_down=False, unit="", nd=2):
    """把趋势块渲染成 <span>。没数据就不输出，交给外层显示"积累中"。"""
    if not blk or blk.get(field) is None:
        return ""
    v = blk[field]
    good = (v < 0) if better_down else (v > 0)
    cls = "n" if abs(v) < 0.005 else ("g" if good else "b")
    arrow = "" if abs(v) < 0.005 else ("↓" if v < 0 else "↑")
    return '<span class="tr %s">%s%s%s</span>' % (cls, arrow, ("%." + str(nd) + "f") % abs(v), unit)


def page_shell(title, desc, canonical, body, ld_json):
    return (
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        "<title>%s</title>\n"
        '<meta name="description" content="%s">\n'
        '<meta name="theme-color" content="#0a0c11">\n'
        "%s"
        '<meta property="og:type" content="article">\n'
        '<meta property="og:title" content="%s">\n'
        '<meta property="og:description" content="%s">\n'
        '<meta property="og:image" content="%s">\n'
        '<meta name="twitter:card" content="summary_large_image">\n'
        "<style>%s</style>\n"
        '<script type="application/ld+json">%s</script>\n'
        "</head>\n<body>\n<div class=\"wrap\">%s</div>\n"
        # 这个托管平台要求每个地址都带 sharecode，站内跳转必须自己把参数带过去，
        # 否则点「其他阵容」会拿到 403。
        "<script>(function(){var q=location.search;if(!q)return;"
        "document.querySelectorAll('a[href]').forEach(function(a){"
        "var h=a.getAttribute('href');"
        "if(!h||/^(https?:|#|mailto:|\\/\\/)/.test(h))return;"
        "if(h.indexOf('sharecode')>-1)return;"
        "a.setAttribute('href',h+(h.indexOf('?')>-1?'&':'?')+q.slice(1));});})();</script>\n"
        "</body>\n</html>\n"
    ) % (
        esc(title), esc(desc),
        ('<link rel="canonical" href="%s">\n' % esc(canonical)) if canonical else "",
        esc(title), esc(desc), esc((canonical.rsplit("/", 2)[0] + "/og.jpg") if canonical else "../og.jpg"),
        CSS, json.dumps(ld_json, ensure_ascii=False, separators=(",", ":")), body,
    )


def unit_html(u, base="../"):
    src = img(u.get("_img", ""))
    cost = u.get("c")
    bits = []
    if u.get("f") is not None:
        bits.append("%s%%" % u["f"])
    if u.get("t"):
        bits.append("%s★" % u["t"])
    sub = " · ".join(bits) if bits else ("%d 费" % cost if cost else "")
    mc = " mc" if u.get("mc") else ""
    pic = ('<img src="%s" alt="%s" loading="lazy" decoding="async">' % (src, esc(u["n"]))) if src else \
        '<span class="ph">%s</span>' % esc(u["n"][:1])
    return (
        '<div class="u%s">%s<span class="n" title="%s">%s</span><span class="c">%s</span></div>'
        % (mc, pic, esc(u["n"]), esc(u["n"]), esc(sub))
    )


def eq_table(c):
    eqs = c.get("eqs") or []
    if not eqs:
        return ""
    rows = []
    for e in eqs:
        ic = img(e.get("ic", ""))
        dcls = "g" if (e.get("d") is not None and e["d"] < 0) else ("b" if (e.get("d") or 0) > 0 else "n")
        rows.append(
            '<tr><td><div class="it">%s<span>%s</span></div></td>'
            '<td class="num">%s%%</td><td class="num">%s</td>'
            '<td class="num"><span class="tr %s">%s</span></td>'
            '<td class="num">%s</td></tr>'
            % ('<img src="%s" alt="%s" loading="lazy">' % (ic, esc(e["n"])) if ic else "",
               esc(e["n"]), fmt(e.get("p"), 1), fmt(e.get("a"), 2), dcls, sgn(e.get("d"), 2), fmt(e.get("nd"), 2))
        )
    return (
        '<section><h2>主C %s 的装备胜率 <em>样本取自钻石 I+ 排位，胜率口径为「带它的对局平均名次」</em></h2>'
        "<table><thead><tr><th>装备</th><th class=\"num\">出场</th><th class=\"num\">平均名次</th>"
        "<th class=\"num\">Δ名次</th><th class=\"num\">必要性</th></tr></thead><tbody>%s</tbody></table>"
        '<div class="note" style="margin:9px 0 0">必要性 = 不带它时名次下滑多少，越高越核心；'
        "Δ名次 = 带它时名次怎么变，<b>负值更好</b>。两者含义不同，不要看成一回事。</div></section>"
        % (esc(c.get("eqWho", "")), "".join(rows))
    )


def item_chips(c):
    its = c.get("items") or []
    if not its:
        return ""
    chips = "".join(
        '<span class="chip">%s%s</span>'
        % (('<img src="%s" alt="%s" loading="lazy">' % (img(i.get("p", "")), esc(i["n"]))) if i.get("p") else "", esc(i["n"]))
        for i in its
    )
    return '<section><h2>主C %s 的推荐出装</h2><div class="chips">%s</div></section>' % (esc(c.get("itemWho", "")), chips)


def rec_html(c):
    rec = c.get("rec") or []
    if not rec:
        return ('<section><h2>强化符文</h2><div class="note" style="margin:0">'
                "该阵容暂无与弈子或羁绊直接对应的符文，不硬凑推荐。</div></section>")
    rows = "".join(
        '<div class="rec">%s<span class="rn">%s</span><span class="rw" title="%s">%s</span><span class="ro">%s</span></div>'
        % (('<img src="%s" alt="%s" loading="lazy">' % (img(r.get("i", "")), esc(r["n"]))) if r.get("i") else "",
           esc(r["n"]), esc(r.get("why", "")), esc(r.get("why", "")), esc(r.get("o", "")))
        for r in rec
    )
    return '<section><h2>该抢的符文 <em>按与这套阵容的关联度排序，优先 %d 个</em></h2><div class="recs">%s</div></section>' % (len(rec), rows)


def opening_html(c):
    op = (c.get("opening") or "").strip()
    tags = c.get("tags") or []
    if not op and not tags:
        return ""
    body = ""
    if op:
        body += '<div class="code" style="font-family:inherit;font-size:13px;color:var(--text);line-height:1.7">%s</div>' % esc(op)
    if tags:
        body += '<div class="chips" style="margin-top:9px">%s</div>' % "".join(
            '<span class="chip" style="font-size:11.5px">%s</span>' % esc(t) for t in tags)
    return '<section><h2>开局思路 <em>前四阶段怎么走</em></h2>%s</section>' % body


def phases_html(c):
    ph = c.get("phases") or []
    if not ph:
        return ""
    out = []
    for p in ph:
        if p["kind"] == "note":
            out.append('<div class="step"><p style="color:var(--dim)">%s</p></div>' % esc(p["text"]))
        else:
            out.append('<div class="step"><span class="tag">%s</span><p>%s</p></div>' % (esc(p["label"]), esc(p["text"])))
    return '<section><h2>运营节奏</h2><div class="steps">%s</div></section>' % "".join(out)


def code_html(c):
    code = c.get("code") or ""
    if not code:
        return ('<section><h2>阵容码</h2><div class="note" style="margin:0">'
                "这套暂无可用阵容码，按上方构成与运营节奏手动搭建。</div></section>")
    return '<section><h2>阵容码 <em>复制后进游戏 → 阵容 → 粘贴</em></h2><div class="code">%s</div></section>' % esc(code)


def auto_summary(c, tr):
    """自动生成一句有信息量的结论，避免每页都是模板话（对收录不利）。"""
    name = c["name"]
    if c["end"] == "pc":
        eqs = c.get("eqs") or []
        m = c.get("m") or {}
        bits = []
        if m:
            bits.append("钻石 I+ 排位平均名次 <b>%s</b>、前四率 <b>%s%%</b>，样本 %s 场"
                        % (fmt(m.get("avp")), fmt(m.get("top4"), 1), ("%d" % m["n"]) if m.get("n") else "—"))
        if eqs:
            core = max(eqs, key=lambda e: (e.get("nd") or -9))
            worst = min(eqs, key=lambda e: (e.get("nd") if e.get("nd") is not None else 9))
            bits.append("主C <b>%s</b> 最核心的装备是 <b>%s</b>（不带它名次下滑 %s）"
                        % (esc(c.get("eqWho", "")), esc(core["n"]), fmt(core.get("nd"))))
            if worst and worst["n"] != core["n"]:
                wnd = worst.get("nd")
                if wnd is not None and wnd < -0.05:
                    bits.append("而 <b>%s</b> 的必要性为 %s，属于可不带的位" % (esc(worst["n"]), fmt(wnd)))
                elif wnd is not None and abs(wnd) < 0.05:
                    bits.append("而 <b>%s</b> 的必要性接近零，是可替换位" % esc(worst["n"]))
        if tr and tr.get("p") and tr["p"].get("avp") is not None:
            v = tr["p"]["avp"]
            bits.append("较 %s 名次%s <b>%s</b>" % (tr["p"]["date"], "上升" if v < 0 else ("下降" if v > 0 else "持平"),
                                                  fmt(abs(v))))
        return "；".join(bits) + "。"
    bits = ["%s 评级" % esc(c["tier"])]
    if c.get("itemWho"):
        bits.append("主C <b>%s</b>" % esc(c["itemWho"]))
    if c.get("code"):
        bits.append("可直接粘贴阵容码")
    if c.get("rec"):
        bits.append("优先符文中关联度最高的是 <b>%s</b>" % esc(c["rec"][0]["n"]))
    return "、".join(bits) + "。"


def load_img():
    for name in ("img_paths.json", "img.json"):
        p = os.path.join(DATA, name)
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    return {}


def load_base():
    p = os.path.join(DATA, "site.json")
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8")).get("base", "").rstrip("/")
    return ""


def main():
    sd_path = os.path.join(DATA, "site_data.json")
    if not os.path.exists(sd_path):
        sys.exit("缺 data/site_data.json，先跑 build_site.py")
    sd = json.load(open(sd_path, encoding="utf-8"))
    comps = sd["comps"]
    trend = sd.get("trend") or {"meta": {"days": 0}, "comps": {}}
    meta = sd.get("meta", {})
    IMG = load_img()
    base = load_base()

    os.makedirs(OUTDIR, exist_ok=True)
    days = (trend.get("meta") or {}).get("days", 0)

    # 先把图标挂到弈子上，再算 slug
    for i, c in enumerate(comps):
        c["_slug"] = slug_for(c["end"], c["name"], i)
        units = c.get("uinfo") or c.get("units") or []
        for u in units:
            u["_img"] = IMG.get("units", {}).get(u["n"], "")
        for r in c.get("rec") or []:
            r["i"] = IMG.get("augs", {}).get(r["n"], "")
        for it in c.get("items") or []:
            it["p"] = IMG.get("items", {}).get(it["n"], "")

    written = []
    for c in comps:
        tr = (trend.get("comps") or {}).get(c["name"]) or {}
        m = c.get("m") or {}
        slug = c["_slug"]

        if c["end"] == "pc":
            title = "S19 %s 阵容出装与数据｜前四率 %s%%" % (c["name"], fmt(m.get("top4"), 1))
            desc = ("云顶之弈 S19「%s」实测阵容：平均名次 %s、前四率 %s%%、吃鸡率 %s%%、出场率 %s%%，"
                    "样本 %s 场。含主C %s 的装备胜率表与优先符文。"
                    % (c["name"], fmt(m.get("avp")), fmt(m.get("top4"), 1), fmt(m.get("top1"), 1),
                       fmt(m.get("play"), 1), ("%d" % m["n"]) if m.get("n") else "—", c.get("eqWho", "")))
        else:
            has_eq = bool(c.get("items"))
            title = "S19 %s %s｜金铲铲 %s" % (
                c["name"], "阵容码与出装" if has_eq else "阵容码与运营", c["tier"])
            desc = ("金铲铲之战 S19「%s」%s 阵容：%s运营节奏、可复制阵容码与优先符文推荐。"
                    % (c["name"], c["tier"],
                       ("主C %s 出装、" % c.get("itemWho", "")) if has_eq else "开局思路与"))

        canonical = ("%s/comps/%s.html" % (base, slug)) if base else ""

        units = c.get("uinfo") or c.get("units") or []
        traits = "".join('<span class="trait">%s</span>' % esc(t) for t in c.get("traits") or [])

        # 指标区（只有云顶有实测数字）
        if c["end"] == "pc" and m:
            prow = tr.get("p")
            kv = [
                ("平均名次", fmt(m.get("avp")), trend_html(prow, "avp", True)),
                ("前四率", "%s%%" % fmt(m.get("top4"), 1), trend_html(prow, "top4")),
                ("吃鸡率", "%s%%" % fmt(m.get("top1"), 1), trend_html(prow, "top1")),
                ("出场率", "%s%%" % fmt(m.get("play"), 1), trend_html(prow, "play", unit="pt")),
                ("样本", "%s 场" % ("%d" % m["n"] if m.get("n") else "—"), ""),
            ]
            mrow = '<div class="mrow">%s</div>' % "".join(
                '<span class="kv">%s<b>%s</b>%s</span>' % (k, v, t) for k, v, t in kv)
            if prow:
                when = prow.get("date", "")
                note = "指标为钻石 I+ 排位实测，箭头是较 %s 的变化；数据每 6 小时采集。" % esc(when)
                if (trend.get("meta") or {}).get("patchChanged"):
                    note += " <b>注意：期间补丁已更新，跨补丁对比仅供参考。</b>"
            else:
                note = ("指标为钻石 I+ 排位实测。趋势已开始积累（第 %d 天），"
                        "明天起这里会显示较昨日的变化。" % max(days, 1))
            mrow += '<div class="note">%s</div>' % note
        else:
            mrow = ""

        rel = [x for x in comps if x["end"] == c["end"] and x["name"] != c["name"]]
        rel.sort(key=lambda x: (TIER_ORDER.get(x["tier"], 9),
                                -(x["m"]["play"] if x.get("m") else 0)))
        rel_html = "".join(
            '<a href="%s.html"><span class="t%s">%s</span><span>%s</span><span class="mv">%s</span></a>'
            % (x["_slug"], esc(x["tier"]).replace(".", ""), esc(x["tier"]), esc(x["name"]),
               ("名次 " + fmt(x["m"]["avp"])) if x.get("m") else "")
            for x in rel[:5])

        ld = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "Article", "headline": title, "description": desc,
                 "inLanguage": "zh-CN",
                 "dateModified": meta.get("collected", ""),
                 "author": {"@type": "Organization", "name": "S19 双端阵容库"},
                 "publisher": {"@type": "Organization", "name": "S19 双端阵容库"},
                 "about": {"@type": "Thing", "name": "云顶之弈 S19 阵容" if c["end"] == "pc" else "金铲铲之战 S19 阵容"}},
                {"@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "阵容库",
                     "item": (base + "/") if base else "/"},
                    {"@type": "ListItem", "position": 2, "name": "全部阵容",
                     "item": (base + "/comps/") if base else "/comps/"},
                    {"@type": "ListItem", "position": 3, "name": c["name"]},
                ]},
            ],
        }

        body = (
            '<div class="crumb"><a href="../index.html">S19 双端阵容库</a> / '
            '<a href="index.html">全部阵容</a> / %s</div>'
            "<h1>S19 %s 阵容%s</h1>"
            '<div class="badges"><span class="badge t%s">%s</span>'
            '<span class="badge %s">%s</span>%s</div>'
            '<div class="lead">%s</div>%s%s'
            "%s%s"  # eq_table / item_chips
            "%s%s%s%s"  # opening / phases / code / rec
            '<section><h2>%s里的其他阵容</h2><div class="rel">%s</div></section>'
            "<footer>数据来源：Riot 官方 API 排位实排（钻石 I+），经 maomitft 强度接口汇总；"
            "当前补丁 <b>%s</b>，采集于 <b>%s</b>。<br>"
            "本页为玩家向同人数据站，与 Riot Games、腾讯无关；游戏素材版权归原权利人所有。</footer>"
            % (
                esc(c["name"]), esc(c["name"]),
                "出装与数据" if c["end"] == "pc" else ("码与出装" if c.get("items") else "码与运营"),
                esc(c["tier"]).replace(".", ""), esc(c["tier"]),
                c["end"], "云顶实测" if c["end"] == "pc" else "铲端口径",
                ('<span class="badge">主C %s</span>' % esc(c.get("itemWho") or c.get("eqWho") or ""))
                if (c.get("itemWho") or c.get("eqWho")) else "",
                auto_summary(c, tr),
                mrow,
                '<div class="traits">%s</div>' % traits if traits else "",
                '<section><h2>阵容构成 <em>点击卡片查看的核心指标在首页可交互筛选</em></h2>'
                '<div class="units">%s</div></section>' % "".join(unit_html(u) for u in units) if units else "",
                eq_table(c) if c["end"] == "pc" else item_chips(c),
                opening_html(c),
                phases_html(c),
                code_html(c) if c["end"] == "jcc" else "",
                rec_html(c),
                "云顶" if c["end"] == "pc" else "金铲铲",
                rel_html,
                esc(meta.get("patch", "")), esc(meta.get("collected", "")[:16].replace("T", " ")),
            )
        )

        html = page_shell(title, desc, canonical, body, ld)
        fp = os.path.join(OUTDIR, slug + ".html")
        open(fp, "w", encoding="utf-8").write(html)
        written.append((c, slug, os.path.getsize(fp)))

    # 列表页
    groups = []
    for end, label, hint in (("jcc", "金铲铲", "含出装与运营节奏，可直接复制阵容码"),
                             ("pc", "云顶之弈", "钻石 I+ 排位实测，含 AVP 与前四率")):
        items = [c for c in comps if c["end"] == end]
        rows = "".join(
            '<a href="%s.html"><span class="t%s">%s</span><span>%s</span><span class="mv">%s</span></a>'
            % (c["_slug"], esc(c["tier"]).replace(".", ""), esc(c["tier"]), esc(c["name"]),
               ("名次 " + fmt(c["m"]["avp"])) if c.get("m") else ("含码" if c.get("code") else ""))
            for c in items)
        groups.append('<section><h2>%s <em>%s</em></h2><div class="rel">%s</div></section>' % (label, hint, rows))

    hub_body = (
        '<div class="crumb"><a href="../index.html">S19 双端阵容库</a> / 全部阵容</div>'
        "<h1>S19 全部阵容索引</h1>"
        '<div class="lead">共 %d 套（金铲铲 %d · 云顶 %d）。每套一个独立页面，含构成、出装、符文与数据口径。</div>'
        "%s"
        "<footer>补丁 <b>%s</b>，采集于 <b>%s</b>。数据来源：Riot 官方 API 排位实排。</footer>"
        % (len(comps), sum(1 for c in comps if c["end"] == "jcc"), sum(1 for c in comps if c["end"] == "pc"),
           "".join(groups), esc(meta.get("patch", "")), esc(meta.get("collected", "")[:16].replace("T", " ")))
    )
    hub = page_shell("S19 全部阵容索引｜金铲铲 + 云顶 %d 套" % len(comps),
                     "S19 金铲铲与云顶之弈全部 %d 套阵容的索引页，逐套含构成、出装、符文与数据口径。" % len(comps),
                     (base + "/comps/") if base else "",
                     hub_body,
                     {"@context": "https://schema.org", "@type": "CollectionPage",
                      "name": "S19 全部阵容索引", "inLanguage": "zh-CN"})
    open(os.path.join(OUTDIR, "index.html"), "w", encoding="utf-8").write(hub)

    # sitemap + robots（有域名才写绝对地址，否则只写相对站内路径对收录无意义）
    if base:
        urls = [(base + "/", "1.0"), (base + "/comps/", "0.8")] + \
               [("%s/comps/%s.html" % (base, s), "0.7") for _, s, _ in written]
        sm = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for u, pri in urls:
            sm.append("  <url><loc>%s</loc><changefreq>daily</changefreq><priority>%s</priority></url>" % (u, pri))
        sm.append("</urlset>")
        open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
        open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8").write(
            "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % base)

    total = sum(s for _, _, s in written)
    print("详情页 %d 个｜列表页 1 个｜合计 %.0f KB｜平均 %.0f KB/页"
          % (len(written), total / 1024, total / 1024 / max(len(written), 1)))
    if base:
        print("sitemap.xml %d 条 URL｜base=%s" % (len(written) + 2, base))
    else:
        print("未配置域名（data/site.json 的 base），跳过 sitemap")


if __name__ == "__main__":
    main()
