# -*- coding: utf-8 -*-
"""合并音标（词目严格按老师 PDF），并修正 PDF 里的软换行/排版残留。"""
import json
import re

PDF = r"E:\dsh-workspace\english1604\pdf_words.json"
KB = r"E:\dsh-workspace\english1604\final.json"
OUT = r"E:\dsh-workspace\english1604\design_words.json"

# PDF 里单词被软换行切断的残留
WORD_FIX = {"advertise-ment": "advertisement"}

# 词表里缺、但需要显示的补充音标（英式为主）
PH_EXTRA = {
    "advertisement": "/ədˈvɜːtɪsmənt/",
    "photograph": "/ˈfəʊtəɡrɑːf/",
    "percent": "/pəˈsent/",
    "mr.": "/ˈmɪstə(r)/",
    "mrs.": "/ˈmɪsɪz/",
    "ms.": "/mɪz/",
    "p.m.": "/ˌpiː ˈem/",
    "organize": "/ˈɔːɡənaɪz/",
    "organise": "/ˈɔːɡənaɪz/",
    "realize": "/ˈrɪəlaɪz/",
    "realise": "/ˈrɪəlaɪz/",
    "kilogram": "/ˈkɪləɡræm/",
    "kilometer": "/kɪˈlɒmɪtə(r)/",
    "kilometre": "/kɪˈlɒmɪtə(r)/",
    "anyone": "/ˈenɪwʌn/",
    "anybody": "/ˈenibɒdi/",
    "colour": "/ˈkʌlə(r)/",
    "dialog": "/ˈdaɪəlɒɡ/",
    "favorite": "/ˈfeɪvərɪt/",
    "honor": "/ˈɒnə(r)/",
    "humor": "/ˈhjuːmə(r)/",
    "neighbor": "/ˈneɪbə(r)/",
    "theater": "/ˈθɪətə(r)/",
    "toward": "/təˈwɔːd/",
    "according to": "/əˈkɔːdɪŋ tə/",
    "ice cream": "/ˈaɪs kriːm/",
    "ice-cream": "/ˈaɪs kriːm/",
    "kung fu": "/ˌkʊŋ ˈfuː/",
    "mall": "/mɔːl/",
    "shopping mall": "/ˈʃɒpɪŋ mɔːl/",
}

# 特定条目的释义排版修正
GLOSS_FIX = {
    1102: "adj. 公共的，公立的；公众的，百姓的；公开的，众所周知的\nn.（与 the 连用）民众，百姓",
}


def variants(w: str):
    base = w.lower().strip()
    base = base.replace("’", "'")
    out = [base]
    no_par = re.sub(r"\s*\([^)]*\)", "", base)          # colo(u)r -> color? color 去掉 u; a (an) -> a
    inner = re.sub(r"\(([^)]*)\)", r"\1", base)          # colo(u)r -> colour
    for v in (no_par, inner):
        if v not in out:
            out.append(v)
    for v in list(out):
        for part in re.split(r"\s*/\s*", v):
            part = part.strip().rstrip(".").strip()
            if part and part not in out:
                out.append(part)
            if part + "." not in out:
                out.append(part + ".")
    for v in list(out):
        if v not in out:
            continue
        v2 = v.replace("-", "")
        if v2 not in out:
            out.append(v2)
    return out


kb = {}
for r in json.load(open(KB, encoding="utf-8")):
    kb.setdefault(r["word"].lower(), r.get("phonetic") or "")
    kb.setdefault(r["word"].lower().replace("’", "'"), r.get("phonetic") or "")

pdf = json.load(open(PDF, encoding="utf-8"))
rows, missing = [], []

for e in pdf:
    w = WORD_FIX.get(e["word"], e["word"])
    g = e["gloss"]
    g = re.sub(r"(?<=[\u4e00-\u9fff])(modal v\.|n\.|v\.|vt\.|vi\.|adj\.|adv\.|prep\.|pron\.|conj\.|num\.|int\.|art\.|abbr\.|det\.|aux\.)", r" \1", g)
    g = GLOSS_FIX.get(e["no"], g)
    lines = [ln.strip() for ln in g.split("\n") if ln.strip()]

    ph = ""
    for v in variants(w):
        if kb.get(v):
            ph = kb[v]
            break
    if not ph:
        for v in variants(w):
            if PH_EXTRA.get(v):
                ph = PH_EXTRA[v]
                break
    if not ph:
        missing.append(w)
    rows.append({"no": e["no"], "w": w, "ph": ph, "g": lines})

print("rows", len(rows), "with phonetic", sum(1 for r in rows if r["ph"]), "missing", len(missing), missing)
print(json.dumps(rows[26], ensure_ascii=False))
print(json.dumps(rows[971], ensure_ascii=False))
json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
print("saved", OUT, "bytes", len(json.dumps(rows, ensure_ascii=False).encode()))
