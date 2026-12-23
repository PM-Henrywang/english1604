# -*- coding: utf-8 -*-
"""合并 1604 课标词目 + 中考词表(音标/释义) + ECDICT 补缺，产出数据表。"""
import csv, json, re, sys

BASE = r"E:\dsh-workspace\english1604"

# ---------- 1. 词目 ----------
words = [w.strip() for w in open(BASE + r"\words1604.txt", encoding="utf-8") if w.strip()]
print("词目数:", len(words))

# ---------- 2. 中考词表解析 ----------
txt = open(BASE + r"\zhongkao.txt", encoding="utf-8-sig", errors="ignore").read()
txt = txt.replace("\xa0", " ").replace("\ufeff", "")
# 修复行合并：中文/括号后紧跟 "小写词 + 空格 + [" 的地方补换行
txt = re.sub(r"([\u4e00-\u9fff\)）])([a-z][A-Za-z'\- ]{0,18} \[)", r"\1\n\2", txt)

line_re = re.compile(r"^([A-Za-z][^\[\]]{0,25}?)\s*\[([^\[\]]{1,45})\]\s*(.+)$")
raw_zk = {}
for line in txt.split("\n"):
    line = line.strip()
    if not line:
        continue
    m = line_re.match(line)
    if not m:
        continue
    head, phon, gloss = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
    if not re.match(r"^[A-Za-z]", head):
        continue
    key = re.sub(r"[\(（][^\)）]*[\)）]", "", head)
    key = re.sub(r"[\[【][^\]】]*[\]】]", "", key)
    key = key.strip().lower()
    key = re.sub(r"\s+(?:v|n|a|ad|adj|adv|vt|vi|prep|conj|pron|art|num|int|pl)\.?$", "", key)
    key = key.strip(" .,;、:：")
    if not key or " " in key and len(key) > 2:
        # 形如 "a (an)" 已被去括号；多词条目保留原样
        pass
    if key and key not in raw_zk:
        raw_zk[key] = (phon, gloss)
print("中考表条目:", len(raw_zk))

# ---------- 3. ECDICT ----------
ec = {}
with open(BASE + r"\ecdict.csv", encoding="utf-8", errors="ignore", newline="") as f:
    rd = csv.DictReader(f)
    for row in rd:
        w = (row.get("word") or "").strip().lower()
        if w and w not in ec:
            ec[w] = row
print("ECDICT 词条:", len(ec))


def clean_ec_translation(t):
    if not t:
        return ""
    t = t.replace("\\n", "\n")
    parts = [p.strip() for p in re.split(r"[\n;]", t) if p.strip()]
    # 去掉纯数字/网页噪声
    parts = [p for p in parts if not re.fullmatch(r"[\d\s.,%-]+", p)]
    return "；".join(parts[:3])


def ec_phonetic(p):
    if not p:
        return ""
    p = p.strip()
    p = p.replace("'", "ˈ").replace(",", "ˌ")
    if not (p.startswith("/") or p.startswith("[")):
        p = "/" + p + "/"
    return p


rows = []
miss = []
for w in words:
    key = w.lower()
    phon, gloss, src = "", "", ""
    if key in raw_zk:
        phon, gloss = raw_zk[key]
        src = "zk"
        if not phon.startswith("/") and not phon.startswith("["):
            phon = "/" + phon + "/"
    if (not phon or not gloss) and key in ec:
        row = ec[key]
        if not phon:
            phon = ec_phonetic(row.get("phonetic") or "")
        if not gloss:
            gloss = clean_ec_translation(row.get("translation") or "")
        src = src + "+ec" if src else "ec"
    if not gloss:
        miss.append(w)
    rows.append({"word": w, "phonetic": phon, "gloss": gloss, "src": src})

print("完全缺释义:", len(miss), miss[:20])
print("含音标:", sum(1 for r in rows if r["phonetic"]))
print("来源统计:", {s: sum(1 for r in rows if r["src"] == s) for s in set(r["src"] for r in rows)})

with open(BASE + r"\merged.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)

# 抽查
sample = [r for r in rows if r["word"] in ("a", "ability", "bag", "between", "drive", "zoo", "wild", "us", "kung fu", "per cent")]
open(BASE + r"\sample.txt", "w", encoding="utf-8").write(
    "\n".join(f'{r["word"]} | {r["phonetic"]} | {r["gloss"]} | {r["src"]}' for r in sample)
)
