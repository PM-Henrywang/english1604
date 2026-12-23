# -*- coding: utf-8 -*-
"""从老师 PDF 提取 1604 词表：严格按 PDF 的序号 / 单词 / 释义。"""
import json
import re
import pymupdf

SRC = r"C:\Users\henry\Desktop\单词表.pdf"
OUT = r"E:\dsh-workspace\english1604\pdf_words.json"

POS = ("n.", "v.", "vt.", "vi.", "adj.", "adv.", "prep.", "pron.", "conj.",
       "num.", "int.", "art.", "abbr.", "det.", "aux.", "modal v.", "pl.")

doc = pymupdf.open(SRC)


def page_items(page):
    out = []
    for w in page.get_text("words"):
        x0, y0, x1, y1, text = w[0], w[1], w[2], w[3], w[4]
        out.append((round(y0, 1), round(x0, 1), text))
    return out


def is_num(t):
    return re.fullmatch(r"\d{1,4}", t) is not None


entries = []
problems = []

for pno, page in enumerate(doc):
    items = page_items(page)
    # 去掉页眉（y<70）与页脚页码（y>775）
    items = [it for it in items if 70 <= it[0] <= 775]

    nums = [it for it in items if is_num(it[2]) and it[1] < 82]
    for idx, (y, x, t) in enumerate(nums):
        no = int(t)
        y_end = nums[idx + 1][0] - 1 if idx + 1 < len(nums) else 10 ** 6
        body = [it for it in items if y - 1 <= it[0] < y_end and it[1] >= 82]
        word_tokens = [b for b in body if b[1] < 190]
        gloss_tokens = [b for b in body if b[1] >= 190]

        # ---- 单词列：按行拼接，处理 "-" 断行 ----
        wlines = {}
        for by, bx, bt in word_tokens:
            wlines.setdefault(by, []).append((bx, bt))
        word = ""
        for by in sorted(wlines):
            toks = [t for _, t in sorted(wlines[by])]
            seg = " ".join(toks)
            if word.endswith("-"):
                word = word[:-1] + seg
            elif word:
                word = word + " " + seg
            else:
                word = seg
        word = word.replace("( an )", "(an)")

        # ---- 释义列：按行拼接，词性标记另起一行 ----
        glines = {}
        for by, bx, bt in gloss_tokens:
            glines.setdefault(by, []).append((bx, bt))
        gloss = ""
        for by in sorted(glines):
            seg = " ".join(t for _, t in sorted(glines[by]))
            if re.match(r"^(" + "|".join(re.escape(p) for p in POS) + r")", seg):
                gloss = (gloss + "\n" + seg) if gloss else seg
            else:
                gloss = gloss + seg
        gloss = gloss.replace(" \n", "\n").strip()

        if not word or not gloss:
            problems.append((pno + 1, no, word, gloss))
        entries.append({"no": no, "word": word, "gloss": gloss, "page": pno + 1})

print("entries", len(entries), "problems", len(problems))
for p in problems[:20]:
    print("PROBLEM", p)

# 校验序号连续
missing = [i for i in range(1, 1605) if i not in {e["no"] for e in entries}]
dups = [n for n in {e["no"] for e in entries} if sum(1 for e in entries if e["no"] == n) > 1]
print("missing", missing[:20], "len", len(missing), "dups", dups[:20])

entries.sort(key=lambda e: e["no"])
print("first 8:")
for e in entries[:8]:
    print(e["no"], repr(e["word"]), "|", e["gloss"].replace("\n", " / "))
print("last 5:")
for e in entries[-5:]:
    print(e["no"], repr(e["word"]), "|", e["gloss"].replace("\n", " / "))

json.dump(entries, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT)
