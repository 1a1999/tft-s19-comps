# -*- coding: utf-8 -*-
"""校验 item_map：把 tftips 的图标与素材库中该中文名对应图片做图像比对。
距离大的挑出来人工复核，避免 cdragon 译名与素材库错配。
用法：python verify_item_map.py [--keep]
"""
import json
import os
import subprocess
import sys

from PIL import Image

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SITE)
DATA = os.path.join(SITE, "data")
ASSETS = os.path.join(BASE, "assets_s19", "装备")
CACHE = os.path.join(DATA, "verify_icons")
OUTDIR = os.path.join(SITE, "tmp_match")
os.makedirs(CACHE, exist_ok=True)
os.makedirs(OUTDIR, exist_ok=True)


def tid(api):
    """DA_AdaptiveHelm -> adaptivehelm ; DA_Component_BFSword -> component_bfsword"""
    s = api[3:] if api.startswith("DA_") else api
    return s.lower()


def dl(api):
    p = os.path.join(CACHE, tid(api) + ".avif")
    if not os.path.exists(p) or os.path.getsize(p) < 300:
        subprocess.run(["curl", "-sk", "-m", "20",
                        "https://img.tftips.app/item/%s.avif?v=3" % tid(api), "-o", p],
                       capture_output=True)
    return p if os.path.exists(p) and os.path.getsize(p) > 300 else None


def center(im, ratio=0.68):
    w, h = im.size
    dx, dy = int(w * (1 - ratio) / 2), int(h * (1 - ratio) / 2)
    return im.crop((dx, dy, w - dx, h - dy))


def ahash(im, size=16):
    g = im.convert("L").resize((size, size), Image.LANCZOS)
    px = list(g.get_flattened_data()) if hasattr(g, "get_flattened_data") else list(g.getdata())
    avg = sum(px) / len(px)
    return [1 if p > avg else 0 for p in px]


def dhash(im, size=16):
    g = im.convert("L").resize((size + 1, size), Image.LANCZOS)
    w, h = g.size
    px = list(g.get_flattened_data()) if hasattr(g, "get_flattened_data") else list(g.getdata())
    out = []
    for y in range(h):
        for x in range(size):
            out.append(1 if px[y * w + x] > px[y * w + x + 1] else 0)
    return out


def hd(a, b):
    return sum(1 for x, y in zip(a, b) if x != y) / len(a)


def flush(im):
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (0, 0, 0))
        bg.paste(im, mask=im.split()[3])
        return bg
    return im.convert("RGB")


def main():
    m = json.load(open(os.path.join(DATA, "item_map.json"), encoding="utf-8"))
    rows, bad, nodl = [], [], []
    for api, rec in sorted(m["items"].items()):
        zh = rec.get("zh")
        if not zh:
            continue
        af = os.path.join(ASSETS, zh + ".png")
        if not os.path.exists(af):
            rows.append((api, zh, None, "无素材图"))
            continue
        p = dl(api)
        if not p:
            nodl.append(api)
            rows.append((api, zh, None, "下载失败"))
            continue
        try:
            a = flush(Image.open(p))
            b = Image.open(af).convert("RGB")
        except Exception as e:
            rows.append((api, zh, None, "解码失败 %s" % e))
            continue
        a2, b2 = center(a), center(b)
        d = (hd(ahash(a2), ahash(b2)) + hd(dhash(a2), dhash(b2))) / 2
        # 存对比图
        W = 128
        cv = Image.new("RGB", (W * 2 + 6, W), (18, 20, 26))
        cv.paste(a.resize((W, W), Image.LANCZOS), (0, 0))
        cv.paste(b.resize((W, W), Image.LANCZOS), (W + 6, 0))
        cv.save(os.path.join(OUTDIR, "chk_%s.png" % tid(api)))
        rows.append((api, zh, d, "ok"))

    ok = [r for r in rows if isinstance(r[2], float)]
    bad = [r for r in ok if r[2] > 0.16]
    ok.sort(key=lambda x: -x[2])
    print("校验 %d 条，其中可比对 %d 条" % (len(rows), len(ok)))
    if nodl:
        print("下载失败 %d 条：%s" % (len(nodl), nodl))
    print("\n距离最大的 12 条（>0.16 需人工看）：")
    for api, zh, d, st in ok[:12]:
        flag = "  <<< 需复核" if d > 0.16 else ""
        print("  %.3f  %-30s %s%s" % (d, api, zh, flag))
    print("\n结论：%d 条距离 ≤0.16（视为同一图标），%d 条超阈值" %
          (len(ok) - len(bad), len(bad)))
    if bad:
        print("超阈值清单：")
        for api, zh, d, st in bad:
            print("  %.3f  %-30s %s  → tmp_match/chk_%s.png" % (d, api, zh, tid(api)))
    json.dump({"checked": len(ok), "suspect": [{"id": a, "zh": z, "d": round(d, 4)}
                                               for a, z, d, _ in bad]},
              open(os.path.join(DATA, "item_map_verify.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
