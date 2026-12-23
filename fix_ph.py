# -*- coding: utf-8 -*-
import json
p = "design_words.json"
d = json.load(open(p, encoding="utf-8"))
fix = {"application": "/ˌæplɪˈkeɪʃ(ə)n/", "o’clock": "/əˈklɒk/"}
n = 0
for x in d:
    if x["w"] in fix and x.get("ph") != fix[x["w"]]:
        x["ph"] = fix[x["w"]]
        n += 1
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("patched", n, "| missing:", [x["w"] for x in d if not x.get("ph")])
