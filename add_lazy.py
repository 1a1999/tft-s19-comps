# -*- coding: utf-8 -*-
"""给 template.html 里未标注的 <img> 统一补 loading="lazy" decoding="async"。"""
import re

P = r"C:/Users/Administrator/WorkBuddy/2026-12-09-17-08-40/tft_site/template.html"
s = open(P, encoding="utf-8").read()

n_before = len(re.findall(r"<img\b", s))
# 只处理模板字符串里没有 loading 属性的 img
s2 = re.sub(r"<img (?!.*?loading=)", '<img loading="lazy" decoding="async" ', s)
n_after = len(re.findall(r"<img\b", s2))

open(P, "w", encoding="utf-8").write(s2)
print(f"img 标签 {n_before} → {n_after}，新增 lazy 标注 {n_after - n_before}")
print("带 lazy 的:", len(re.findall(r"<img[^>]*loading=\"lazy\"", s2)))
