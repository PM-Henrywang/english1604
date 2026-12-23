# -*- coding: utf-8 -*-
"""最终汇总 v3：课标1604词 + 音标 + 词性 + 释义。"""
import json, re, sys

BASE = r"E:\dsh-workspace\english1604"
words = [w.strip() for w in open(BASE + r"\words1604.txt", encoding="utf-8") if w.strip()]

POS_WORDS = "n|vt|vi|v|adj|adv|ad|a|prep|conj|pron|art|num|int|aux|pl|modal|abbr"
POS_HEAD = re.compile(r"^\s*((?:(?:%s)\.\s*(?:&\s*)?)+)\s*" % POS_WORDS, re.I)
# 只在中文/标点之后插入新的词性标记，避免切到 pron. / adv. 内部
POS_INNER = re.compile(r"(?<=[\u4e00-\u9fff；;，,、）)．])(\s*)((?:%s)\.)(?=\s*[^\s])" % POS_WORDS)


def norm_pos(p):
    p = re.sub(r"(?<![a-z])ad\.", "adv.", p)
    p = re.sub(r"(?<![a-z])a\.", "adj.", p)
    p = re.sub(r"\s*&\s*", " & ", p)
    return re.sub(r"\s+", " ", p).strip()


def segments(gloss):
    g = gloss.replace("\ue008", " ")
    g = re.sub(r"\s*/\s*(?=(?:%s)\.)" % POS_WORDS, "‖", g)   # 'n. / vt.' 之类
    g = POS_INNER.sub(lambda m: "‖" + m.group(2) + " ", g)
    out = []
    for seg in g.split("‖"):
        seg = seg.strip()
        if not seg:
            continue
        m = POS_HEAD.match(seg)
        if m:
            out.append((norm_pos(m.group(1).strip()), seg[m.end():].strip()))
        else:
            out.append(("", seg))
    return out


def merge_gloss(segs, max_senses=4):
    pos, parts = [], []
    for p, t in segs:
        t = re.sub(r"^(?:link|v\.link)\s*", "", t).strip(" ；;，,")
        if not t:
            continue
        if p and p not in pos:
            pos.append(p)
        for s in t.split("；"):
            s = s.strip(" ，,;；")
            if s and s not in parts:
                parts.append(s)
    return " & ".join(pos), "；".join(parts[:max_senses])


# ---------- 中考词表 ----------
txt = open(BASE + r"\zhongkao.txt", encoding="utf-8-sig", errors="ignore").read()
txt = txt.replace("\xa0", " ").replace("\ufeff", "")
txt = re.sub(r"([\u4e00-\u9fff\)）])([a-z][A-Za-z'\- ]{0,18} \[)", r"\1\n\2", txt)
line_re = re.compile(r"^([A-Za-z][^\[\]]{0,40}?)\s*[\[/]([^\[\]/]{1,45})[\]/]\s*(.+)$")
zk = {}
for line in txt.split("\n"):
    m = line_re.match(line.strip())
    if not m:
        continue
    head, phon, gloss = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
    key = re.sub(r"[\(（][^\)）]*[\)）]", "", head)
    key = re.sub(r"[\[【][^\]】]*[\]】]", "", key)
    key = re.split(r"\s*=\s*", key)[0].strip().lower()
    key = re.sub(r"\s+(?:(?:%s)\.?\s*)+$" % POS_WORDS, "", key)
    key = key.strip(" .,;、:：")
    if key and key not in zk:
        zk[key] = (phon, gloss)

# ---------- 有道 / ipa-dict ----------
yd = json.load(open(BASE + r"\youdao.json", encoding="utf-8"))
ipa = {}
for fn in ("ipa_en_US.txt", "ipa_en_UK.txt"):
    for line in open(BASE + "\\" + fn, encoding="utf-8", errors="ignore"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2 and parts[0].strip() and parts[0].strip().lower() not in ipa:
            ipa[parts[0].strip().lower()] = parts[1].strip()

OVERRIDE = {
    "a.m.": ("/ˌeɪ ˈem/", "abbr.", "上午，午前（ante meridiem）"),
    "ai": ("/ˌeɪ ˈaɪ/", "abbr. & n.", "人工智能（Artificial Intelligence）"),
    "pe": ("/ˌpiː ˈiː/", "abbr.", "体育课（physical education）"),
    "tv": ("/ˌtiː ˈviː/", "n.", "电视；电视机"),
    "email": ("/ˈiːmeɪl/", "n. & v.", "电子邮件；发电子邮件"),
    "maths": ("/mæθs/", "n.", "数学"),
    "shorts": ("/ʃɔːts/", "n.", "短裤（复数）；运动短裤"),
    "ant": ("/ænt/", "n.", "蚂蚁"),
    "fireman": ("/ˈfaɪəmən/", "n.", "消防员"),
    "jeans": ("/dʒiːnz/", "n.", "牛仔裤（复数）"),
    "pizza": ("/ˈpiːtsə/", "n.", "比萨饼"),
    "tennis": ("/ˈtenɪs/", "n.", "网球"),
}


def yd_entry(w):
    d = yd.get(w) or {}
    ec = (d.get("ec") or {}).get("word") or []
    if not ec:
        return "", "", ""
    w0 = ec[0]
    phon = (w0.get("ukphone") or w0.get("usphone") or "").strip()
    pos, parts = [], []
    for e in (w0.get("trs") or [])[:6]:
        try:
            text = "".join(e["tr"][0]["l"]["i"]).strip()
        except Exception:
            continue
        if "人名" in text or "【名】" in text:
            continue
        p, t = merge_gloss(segments(text), max_senses=1)
        if not t:
            continue
        if p and p not in pos:
            pos.append(p)
        parts.append(t)
        if len(parts) >= 2:
            break
    return phon, " & ".join(pos), "；".join(parts)


rows, stat = [], {"zk": 0, "yd": 0, "ov": 0}
for w in words:
    key = w.lower()
    phon = pos = gloss = src = ""
    if key in OVERRIDE:
        phon, pos, gloss = OVERRIDE[key]
        src, stat["ov"] = "人工校对", stat["ov"] + 1
    if not gloss and key in zk:
        p, g = zk[key]
        phon = p if p.startswith(("/", "[")) else "/%s/" % p
        pos, gloss = merge_gloss(segments(g))
        src, stat["zk"] = "中考词表", stat["zk"] + 1
    if not gloss:
        phon2, pos2, gloss2 = yd_entry(key.rstrip("."))
        if gloss2:
            phon = ("/%s/" % phon2) if phon2 and not phon2.startswith(("/", "[")) else phon2
            pos, gloss, src = pos2, gloss2, "有道词典"
            stat["yd"] += 1
    if not phon:
        p = ipa.get(key.rstrip("."), "")
        phon = ("/%s/" % p) if p and not p.startswith(("/", "[")) else p
    rows.append({"word": w, "phonetic": phon, "pos": pos, "gloss": gloss, "src": src})

json.dump(rows, open(BASE + r"\final.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("总数", len(rows), stat)
print("无音标:", [r["word"] for r in rows if not r["phonetic"]])
print("无释义:", [r["word"] for r in rows if not r["gloss"]])
print("无词性:", sum(1 for r in rows if not r["pos"]), [r["word"] for r in rows if not r["pos"]])
print("释义>40字:", sum(1 for r in rows if len(r["gloss"]) > 40))
for w in ["a", "bag", "drive", "wild", "us", "best", "more", "water", "look", "some", "cold", "regret",
          "better", "TV", "AI", "a.m.", "PE", "ant", "really", "shorts", "chopsticks", "excited"]:
    r = next((x for x in rows if x["word"] == w), None)
    if r:
        print("%-10s %-18s %-16s %s" % (r["word"], r["phonetic"], r["pos"], r["gloss"]))
