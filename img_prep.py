# -*- coding: utf-8 -*-
"""把用到的图标转 WebP 并生成 base64 映射。"""
import base64
import io
import json
import os

from PIL import Image

BASE = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40"
ASSETS = os.path.join(BASE, "assets_s19")
OUT = os.path.join(BASE, "tft_site", "data")
os.makedirs(OUT, exist_ok=True)

comps = json.load(open(os.path.join(OUT, "comps_enriched.json"), encoding="utf-8"))
augs = json.load(open(os.path.join(OUT, "augments.json"), encoding="utf-8"))

need_units = sorted({u["n"] for c in comps for u in c["units"]})
need_traits = sorted({t for c in comps for t in c["traits"]})
need_augs = sorted({a["name"] for a in augs})
aug_icons = {f[:-4] for f in os.listdir(os.path.join(ASSETS, "海克斯强化")) if f.endswith(".png")}


def enc(path, size, q=82):
    im = Image.open(path).convert("RGBA")
    if im.size != size:
        im = im.resize(size, Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "WEBP", quality=q, method=4)
    return "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()


def pack(dirname, names, size, q=82):
    out, miss = {}, []
    for n in names:
        p = os.path.join(ASSETS, dirname, n + ".png")
        if os.path.exists(p):
            out[n] = enc(p, size, q)
        else:
            miss.append(n)
    return out, miss


units, mu = pack("弈子", need_units, (128, 64))
traits, mt = pack("羁绊", need_traits, (64, 64), q=90)
augmap, ma = pack("海克斯强化", need_augs, (96, 96))

res = {"units": units, "traits": traits, "augs": augmap}
json.dump(res, open(os.path.join(OUT, "img.json"), "w", encoding="utf-8"))

tot = sum(len(v) for v in res.values())
print(f"弈子 {len(units)} 张（缺 {len(mu)}: {mu[:3]}）")
print(f"羁绊 {len(traits)} 张（缺 {len(mt)}: {mt[:3]}）")
print(f"海克斯 {len(augmap)} 张（缺 {len(ma)}: {ma[:5]}）")
print(f"base64 总计 {tot/1024:.0f} KB")

# 检查羁绊图标源质量
for n in need_traits[:3]:
    p = os.path.join(ASSETS, "羁绊", n + ".png")
    im = Image.open(p)
    print("羁绊源", n, im.size, im.mode, os.path.getsize(p), "bytes")
