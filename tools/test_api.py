# -*- coding: utf-8 -*-
"""端到端自测：读写数据、上传照片、检查回读一致、周报结算"""
import json
import urllib.parse
import urllib.request
from datetime import date, timedelta

BASE = "http://127.0.0.1:8765"


def call(method, path, body=None, headers=None):
    url = BASE + urllib.parse.quote(path, safe="/?=&#")
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status, r.read()


today = date.today()
days = [(today - timedelta(days=i)).isoformat() for i in range(6)]

sample = {
    "marks": {"1": 1, "2": 1, "13": 2, "28": 3, "100": 1, "600": 1},
    "checkins": days[:3],
    "daily": {days[0]: {"new": 15, "rev": 20}, days[1]: {"new": 10, "rev": 18}, days[2]: {"new": 8, "rev": 12}},
    "quizzes": [
        {"title": "词汇自测 1", "from": 1, "to": 40, "mode": "英→汉", "done": True,
         "score": "38/40", "at": "11-21", "photo": ""},
        {"title": "词汇自测 2", "from": 41, "to": 80, "mode": "汉→英", "done": False, "score": "", "at": "", "photo": ""},
    ],
    "settings": {"dailyNew": 20, "sample": 12, "reviewCap": 80, "reportDay": "周日 20:00"},
}

st, raw = call("PUT", "/api/data", json.dumps(sample).encode(), {"Content-Type": "application/json"})
print("PUT", st, raw.decode())

st, raw = call("GET", "/api/data")
d = json.loads(raw)
print("GET marks:", d["marks"], "| checkins:", len(d["checkins"]), "| quizzes:", len(d["quizzes"]),
      "| settings.dailyNew:", d["settings"]["dailyNew"])

png = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000a49444154789c6360000002000154a24f6a0000000049454e44ae426082")
st, raw = call("POST", "/api/photo", png, {"X-Filename": "%E6%B5%8B%E8%AF%95.jpg", "Content-Type": "image/jpeg"})
print("PHOTO", st, raw.decode())
path = json.loads(raw)["path"]
st, raw = call("GET", "/" + path)
print("PHOTO GET", st, len(raw), "bytes match:", len(raw) == len(png))

st, raw = call("GET", "/")
print("PAGE", st, len(raw), "bytes; has WORDS:", b"const WORDS = [" in raw)

# 周报结算：上一周有活动，应生成一条 weekly 快照
this_mon = today - timedelta(days=today.weekday())
prev = this_mon - timedelta(days=3)
d["daily"][prev.isoformat()] = {"new": 12, "rev": 9}
d["checkins"] = sorted(set(d["checkins"]) | {prev.isoformat()})
call("PUT", "/api/data", json.dumps(d).encode(), {"Content-Type": "application/json"})
st, raw = call("GET", "/api/data")
w = json.loads(raw)["weekly"]
print("weekly:", w, "| settled:", bool(w) and w[-1]["nw"] >= 12)
