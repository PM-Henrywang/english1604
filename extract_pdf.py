# -*- coding: utf-8 -*-
"""从老师 PDF 中提取 1604 词表（序号 / 单词 / 释义）。"""
import json, re
import pymupdf

SRC = r"C:\Users\henry\Desktop\单词表.pdf"
OUT = r"E:\dsh-workspace\english1604\pdf_raw.txt"

doc = pymupdf.open(SRC)
lines = []
for i, page in enumerate(doc):
    t = page.get_text("text")
    for ln in t.split("\n"):
        s = ln.strip()
        if not s:
            continue
        if s.startswith("2026-2027 学年度自编习题集"):
            continue
        if re.fullmatch(r"\d{1,3}", s) and (i > 0 or True):
            pass
        lines.append(s)
open(OUT, "w", encoding="utf-8").write("\n".join(lines))
print("lines", len(lines), "pages", doc.page_count)
print("\n".join(lines[:40]))
