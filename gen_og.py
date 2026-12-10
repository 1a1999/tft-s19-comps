# -*- coding: utf-8 -*-
"""生成社交分享卡片 og.jpg（1200x630）v2：弈子原画做底纹，文字在上层。"""
import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40"
SITE = os.path.join(BASE, "tft_site")
DIST = os.path.join(SITE, "dist")
W, H = 1200, 630

FONT_B = r"C:/Windows/Fonts/msyhbd.ttc"
FONT_R = r"C:/Windows/Fonts/msyh.ttc"


def font(path, size):
    for i in (0, 1):
        try:
            return ImageFont.truetype(path, size, index=i)
        except Exception:
            continue
    return ImageFont.load_default()


def main():
    bg = Image.new("RGB", (W, H), "#0a0c11")

    # 光晕
    glow = Image.new("RGB", (W, H), "#0a0c11")
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-300, -460, 560, 260], fill="#2c1d52")
    gd.ellipse([760, -320, 1560, 240], fill="#3d2a10")
    glow = glow.filter(ImageFilter.GaussianBlur(140))
    bg = Image.blend(bg, glow, 0.9)

    # 弈子底纹条（2:1 原画，不裁脸）
    paths = json.load(open(os.path.join(SITE, "data", "img_paths.json"), encoding="utf-8"))
    picks = ["阿狸", "萨勒芬妮", "金克丝", "永恩", "佛耶戈", "玛尔扎哈", "拉露恩", "薇恩",
             "卡莎", "泽丽"]
    tiles = []
    for n in picks:
        rel = paths.get("units", {}).get(n)
        if not rel:
            continue
        p = os.path.join(DIST, rel)
        if os.path.exists(p):
            tiles.append(Image.open(p).convert("RGBA"))

    if tiles:
        tw, th, gap = 144, 72, 8
        band = Image.new("RGBA", (W, th), (0, 0, 0, 0))
        x = (W - (len(tiles) * tw + (len(tiles) - 1) * gap)) // 2
        for im in tiles:
            band.paste(im.resize((tw, th), Image.LANCZOS), (x, 0))
            x += tw + gap
        # 整体压暗到 50% 不透明度，作为底纹
        a = band.split()[3].point(lambda v: int(v * 0.5))
        band.putalpha(a)
        by = H - th - 34
        bg.paste(band, (0, by), band)

        # 上边缘渐隐，让文字压得住
        fade = Image.new("L", (W, 200), 0)
        fd = ImageDraw.Draw(fade)
        for i in range(200):
            fd.line([(0, i), (W, i)], fill=int(255 * max(0.0, 1 - i / 200) ** 1.4))
        cover = Image.new("RGB", (W, 200), "#0a0c11")
        bg.paste(cover, (0, by - 200), fade)

    d = ImageDraw.Draw(bg)

    # 网格
    for x in range(0, W, 44):
        d.line([(x, 0), (x, H)], fill="#101319")
    for y in range(0, H, 44):
        d.line([(0, y), (W, y)], fill="#101319")

    # kicker
    d.rounded_rectangle([74, 68, 92, 86], radius=3, fill="#ff4757")
    d.text((104, 66), "S19 · 棱彩音乐盛典　金铲铲 × 云顶之弈", font=font(FONT_R, 21), fill="#8b94a6")

    # 主标题
    d.text((70, 104), "21 套", font=font(FONT_B, 104), fill="#ffffff")
    w1 = d.textlength("21 套", font=font(FONT_B, 104))
    d.text((70 + w1 + 4, 104), "上分阵容", font=font(FONT_B, 104), fill="#c99bff")

    d.text((74, 236), "铲端出装与阵容码 · 云顶钻石 I+ 实排", font=font(FONT_R, 33), fill="#e9ecf2")

    # 数据行
    stats = [("9+12", "铲端/云顶"), ("343", "条强化符文"), ("24", "张奖励表")]
    x = 74
    for num, label in stats:
        d.text((x, 306), num, font=font(FONT_B, 54), fill="#f0c14b")
        wn = d.textlength(num, font=font(FONT_B, 54))
        d.text((x + wn + 12, 330), label, font=font(FONT_R, 22), fill="#8b94a6")
        x += wn + 12 + d.textlength(label, font=font(FONT_R, 22)) + 46

    d.text((74, 394), "金蛋 · 混沌召唤 · 意料之外的意外　全奖励逐条配图", font=font(FONT_R, 24), fill="#5d6577")

    out = os.path.join(DIST, "og.jpg")
    bg.save(out, "JPEG", quality=88, optimize=True)
    print(f"og.jpg {os.path.getsize(out)/1024:.0f} KB  底纹 {len(tiles)} 个")


if __name__ == "__main__":
    main()
