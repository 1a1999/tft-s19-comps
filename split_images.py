# -*- coding: utf-8 -*-
"""把 data/img.json 里内联的 base64 图标拆成独立 webp 文件，生成路径映射。

输出：
  dist/img/<i|u|a|m>/<md5[:10]>.webp
  data/img_paths.json   结构同 img.json，值为 "img/u/1a2b3c4d5e.webp"
文件名用内容哈希，稳定可缓存（同名图标内容不变则路径不变）。
"""
import base64
import hashlib
import json
import os
import re

SITE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(SITE)
DATA = os.path.join(SITE, "data")
DIST = os.path.join(SITE, "dist")

PREFIX = {"items": "i", "units": "u", "augs": "a", "misc": "m", "traits": "t"}


def main():
    img = json.load(open(os.path.join(DATA, "img.json"), encoding="utf-8"))
    paths = {}
    total = 0
    written = 0

    for group, mapping in img.items():
        if group not in PREFIX:
            continue
        pf = PREFIX[group]
        outdir = os.path.join(DIST, "img", pf)
        os.makedirs(outdir, exist_ok=True)
        paths[group] = {}

        for key, val in mapping.items():
            if not isinstance(val, str) or not val.startswith("data:image"):
                continue
            m = re.match(r"data:image/(\w+);base64,(.+)", val)
            if not m:
                continue
            ext, b64 = m.group(1), m.group(2)
            raw = base64.b64decode(b64)
            total += len(raw)

            h = hashlib.md5(raw).hexdigest()[:10]
            fn = f"{h}.{ext}"
            fp = os.path.join(outdir, fn)
            if not os.path.exists(fp):
                with open(fp, "wb") as f:
                    f.write(raw)
                written += 1

            paths[group][key] = f"img/{pf}/{fn}"

    json.dump(paths, open(os.path.join(DATA, "img_paths.json"), "w", encoding="utf-8"),
              ensure_ascii=False)

    n = sum(len(v) for v in paths.values())
    print(f"图标 {n} 张 → 文件 {written} 个新增，二进制共 {total / 1024:.0f} KB")
    for g in paths:
        print(f"  {g}: {len(paths[g])}")


if __name__ == "__main__":
    main()
