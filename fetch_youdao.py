# -*- coding: utf-8 -*-
"""为中考表缺失的词从有道词典拉取音标和简明释义。"""
import json, time, urllib.request, urllib.parse, os

BASE = r"E:\dsh-workspace\english1604"
rows = json.load(open(BASE + r"\merged.json", encoding="utf-8"))
todo = [r["word"].lower() for r in rows if r["src"] == "ec" or not r["phonetic"]]
todo = list(dict.fromkeys(todo))
print("需抓取:", len(todo))

cache_path = BASE + r"\youdao.json"
cache = json.load(open(cache_path, encoding="utf-8")) if os.path.exists(cache_path) else {}

opener = urllib.request.build_opener()
opener.addheaders = [("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)")]

for i, w in enumerate(todo, 1):
    if w in cache and cache[w]:
        continue
    url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(w) + \
          "&dicts=" + urllib.parse.quote('{"count":1,"dicts":[["ec"]]}')
    for attempt in range(3):
        try:
            with opener.open(url, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8", "ignore"))
            cache[w] = data
            break
        except Exception as e:
            time.sleep(1.5 * (attempt + 1))
    if i % 25 == 0:
        json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False)
        print(i, "/", len(todo), flush=True)
    time.sleep(0.25)

json.dump(cache, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False)
print("完成，缓存", len(cache))
