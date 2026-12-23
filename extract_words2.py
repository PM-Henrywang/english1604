# -*- coding: utf-8 -*-
"""按表格横线切行 + 同行 y 聚类，从老师 PDF 精确提取 1604 词表。"""
import json
import re
import pymupdf

SRC = r"C:\Users\henry\Desktop\单词表.pdf"
OUT = r"E:\dsh-workspace\english1604\pdf_words.json"

POS = ("modal v.", "n.", "v.", "vt.", "vi.", "adj.", "adv.", "prep.", "pron.",
       "conj.", "num.", "int.", "art.", "abbr.", "det.", "aux.", "pl.")
POS_RE = re.compile(r"^(" + "|".join(re.escape(p) for p in POS) + r")$")

doc = pymupdf.open(SRC)


def cluster(rows, tol=2.5):
    """把 y 相近的 token 归到同一视觉行。"""
    out = []
    for y, x, t in sorted(rows):
        if out and abs(y - out[-1][0]) <= tol:
            out[-1][1].append((x, t))
        else:
            out.append([y, [(x, t)]])
    return out


entries, warn = [], []

for pno, page in enumerate(doc):
    ys = []
    for d in page.get_drawings():
        r = d["rect"]
        if d.get("color") == (0.0, 0.0, 0.0) and r.width > 400 and r.height < 1.5:
            ys.append(round(r.y0, 1))
    ys = sorted(set(ys))

    toks = [(round(w[1], 1), round(w[0], 1), w[4]) for w in page.get_text("words")]
    toks = [t for t in toks if 50 <= t[0] <= 800 and 50 <= t[1] <= 550]
    toks = [t for t in toks if not (t[0] < 65 and t[2].startswith("2026"))]
    toks = [t for t in toks if not (t[0] > 775 and 250 < t[1] < 320 and t[2].isdigit())]
    toks = [t for t in toks if t[0] > 66]          # 跳过表格上方的表头/正文（y<=66）

    for i in range(len(ys) - 1):
        top, bot = ys[i], ys[i + 1]
        band = [t for t in toks if top + 0.5 <= t[0] < bot - 0.5]
        if not band:
            continue
        col1 = [(y, x, t) for y, x, t in band if x < 82]
        col2 = [(y, x, t) for y, x, t in band if 82 <= x < 190]
        col3 = [(y, x, t) for y, x, t in band if x >= 190]
        if not col1 or not col2:
            continue
        no_txt = "".join(t for _, _, t in sorted(col1))
        if not no_txt.isdigit():          # 表头 "单词"
            continue
        no = int(no_txt)

        word = ""
        for y, group in cluster(col2):
            seg = " ".join(t for _, t in sorted(group))
            if word.endswith("-"):
                word = word[:-1] + seg
            elif word:
                word += " " + seg
            else:
                word = seg

        glines = []
        for y, group in cluster(col3):
            seq = [t for _, t in sorted(group)]
            cur = []
            for t in seq:
                if POS_RE.match(t) and cur:
                    glines.append(" ".join(cur))
                    cur = [t]
                else:
                    cur.append(t)
            if cur:
                glines.append(" ".join(cur))
        # 续行（不以词性开头）并到上一条
        merged = []
        for g in glines:
            if merged and not POS_RE.match(g.split(" ")[0]):
                merged[-1] += g
            else:
                merged.append(g)
        gloss = "\n".join(g for g in merged if g).strip()

        if not word or not gloss:
            warn.append((pno + 1, no, word, gloss))
        entries.append({"no": no, "word": word, "gloss": gloss, "page": pno + 1})

nos = [e["no"] for e in entries]
print("entries", len(entries), "warn", len(warn), warn[:5])
print("missing", sorted(set(range(1, 1605)) - set(nos)))
print("dups", sorted({n for n in nos if nos.count(n) > 1}))

entries.sort(key=lambda e: e["no"])
for e in entries[:8]:
    print(e["no"], repr(e["word"]), "|", e["gloss"].replace("\n", " ⏎ "))
print("...")
for e in entries[1100:1106]:
    print(e["no"], repr(e["word"]), "|", e["gloss"].replace("\n", " ⏎ "))

json.dump(entries, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT)
