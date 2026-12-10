# -*- coding: utf-8 -*-
"""把 dist 打包成可直接上传 Cloudflare Pages 的 zip；可选把域名写进 SEO 标签。

用法：
    python deploy_prep.py                 # 不带域名，只打包（SEO 标签不动）
    python deploy_prep.py jcc-comps.com   # 带域名，补齐 canonical/og:url/og:image/sitemap/robots

产物：
    tft_site/deploy/         可上传的目录
    tft_site/deploy.zip      可直接拖进 Cloudflare Pages 的压缩包
"""
import json
import os
import shutil
import sys
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SITE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(SITE, "dist")
OUT = os.path.join(SITE, "deploy")
ZIP = os.path.join(SITE, "deploy.zip")
STATIC = os.path.join(SITE, "static")

SITE_NAME = "金铲铲 S19 阵容与符文库"
SITE_DESC = ("金铲铲之战 S19 棱彩音乐盛典：17 套实测上分阵容（含出装与运营过渡）、"
             "343 条强化符文、24 张奖励机制表，图标齐全，手机可查。")


def build_html(html: str, url: str) -> str:
    """补齐依赖域名的头部标签，幂等：已有 canonical 就跳过。"""
    if '<link rel="canonical"' in html:
        html = __import__("re").sub(r'<link rel="canonical"[^>]*>', "", html)

    # og:image 必须是绝对地址，否则微信/QQ 抓不到封面
    html = html.replace('content="og.jpg"', 'content="%sog.jpg"' % url)

    ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": url,
        "inLanguage": "zh-CN",
        "description": SITE_DESC,
    }
    block = (
        '<link rel="canonical" href="%s">\n'
        '<meta property="og:url" content="%s">\n'
        '<script type="application/ld+json">%s</script>\n'
    ) % (url, url, json.dumps(ld, ensure_ascii=False, separators=(",", ":")))

    return html.replace("</head>", block + "</head>", 1)


def main():
    domain = sys.argv[1].strip().lower() if len(sys.argv) > 1 else ""
    domain = domain.replace("https://", "").replace("http://", "").strip("/")

    if not os.path.isdir(DIST):
        sys.exit("找不到 dist 目录，先跑 build_site.py")

    # 静态资源（og.jpg / qr.png 等不由构建生成）每次同步进 dist，
    # 这样 dist 可以整体不入库，云端构建也不会丢分享图和二维码。
    if os.path.isdir(STATIC):
        for name in os.listdir(STATIC):
            src = os.path.join(STATIC, name)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(DIST, name))

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    shutil.copytree(DIST, OUT)

    if domain:
        url = "https://%s/" % domain
        idx = os.path.join(OUT, "index.html")
        html = open(idx, encoding="utf-8").read()
        html = build_html(html, url)
        open(idx, "w", encoding="utf-8").write(html)

        # build_pages.py 已经写出覆盖全部详情页的 sitemap/robots，别用单页版本覆盖它
        smp = os.path.join(OUT, "sitemap.xml")
        already = os.path.exists(smp) and open(smp, encoding="utf-8").read().count("<url>") > 1
        if not already:
            with open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8") as f:
                f.write("User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n" % url)

            with open(smp, "w", encoding="utf-8") as f:
                f.write(
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                    "  <url>\n"
                    "    <loc>%s</loc>\n"
                    "    <changefreq>daily</changefreq>\n"
                    "    <priority>1.0</priority>\n"
                    "  </url>\n"
                    "</urlset>\n" % url
                )
        print("已写入域名: %s" % url)
        print("  canonical / og:url / og:image 绝对化 / JSON-LD")
        print("  sitemap.xml%s / robots.txt"
              % ("（沿用 build_pages 的多页版本）" if already else ""))

    # 打包：zip 内顶层就是 index.html，Cloudflare 直接上传不会多一层目录
    n = 0
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, _, files in os.walk(OUT):
            for fn in files:
                fp = os.path.join(root, fn)
                arc = os.path.relpath(fp, OUT).replace("\\", "/")
                z.write(fp, arc)
                n += 1

    size = os.path.getsize(ZIP) / 1024 / 1024
    print("已打包 %d 个文件 → deploy.zip (%.2f MB)" % (n, size))
    print("上传方式：Cloudflare Dashboard → Workers & Pages → Create → Pages → Upload assets")


if __name__ == "__main__":
    main()
