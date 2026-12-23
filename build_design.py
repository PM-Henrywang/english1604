# -*- coding: utf-8 -*-
"""把词表数据注入设计稿模板，生成可直接打开的单文件 HTML。"""
import json

ROOT = r"E:\dsh-workspace\english1604"
tpl = open(ROOT + r"\design\index.template.html", encoding="utf-8").read()
words = json.load(open(ROOT + r"\design_words.json", encoding="utf-8"))
data = json.dumps(words, ensure_ascii=False, separators=(",", ":"))
html = tpl.replace("__WORDS__", data)
open(ROOT + r"\design\index.html", "w", encoding="utf-8").write(html)
print("wrote index.html", len(html.encode()), "bytes,", len(words), "words")
