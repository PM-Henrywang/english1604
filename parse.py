import re, json, io, sys

base = r"E:\dsh-workspace\english1604"

h = open(base + r"\src.html", encoding="utf-8", errors="ignore").read()
m = re.search(r'<pre class="wp-block-code"><code>(.*?)</code></pre>', h, re.S)
words = [w.strip() for w in m.group(1).split("\n") if w.strip()]
print("raw lines:", len(words))
print("unique:", len(set(w.lower() for w in words)))
open(base + r"\words1604.txt", "w", encoding="utf-8").write("\n".join(words))
print("first:", words[:5], "last:", words[-5:])

# parse zhongkao
txt = open(base + r"\zhongkao.txt", encoding="utf-8", errors="ignore").read()
lines = [l.rstrip() for l in txt.split("\n")]
entries = {}
cur = None
head_re = re.compile(r'^([A-Za-z][A-Za-z0-9 .\'\-]*(?:\([^)]*\))?)\s*(\[[^\]]*\]|/[^/]*/)\s*(.*)$')
for l in lines:
    s = l.strip()
    if not s:
        continue
    mm = head_re.match(s)
    if mm:
        head = mm.group(1).strip()
        phon = mm.group(2)
        rest = mm.group(3).strip()
        entries[head] = (phon, rest)
    else:
        # maybe headword without phonetic
        mm2 = re.match(r'^([A-Za-z][A-Za-z .\'\-]*?)\s{2,}(.*)$', s)
        if mm2:
            entries.setdefault(mm2.group(1).strip(), ("", mm2.group(2).strip()))
print("zhongkao entries:", len(entries))
json.dump(entries, open(base + r"\zhongkao.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# coverage
def norm(w):
    w = w.lower()
    w = re.sub(r"\(.*?\)", "", w).strip()
    return w

keys = {}
for k in entries:
    keys.setdefault(norm(k), k)
missing = [w for w in words if norm(w) not in keys]
print("missing:", len(missing))
print(missing)
