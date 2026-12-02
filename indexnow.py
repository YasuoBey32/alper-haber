#!/usr/bin/env python3
"""Deploy sonrasi: data/indexnow_bekleyen.json'daki URL'leri IndexNow'a gonderir."""
import json, os, urllib.request
p = "data/indexnow_bekleyen.json"
if not os.path.exists(p): raise SystemExit
d = json.load(open(p))
if not d["urlList"]: print("yeni url yok"); raise SystemExit
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=json.dumps(d).encode(), headers={"Content-Type": "application/json; charset=utf-8"})
try:
    with urllib.request.urlopen(req, timeout=30) as r: print("indexnow", r.status, len(d["urlList"]))
    with open("data/indexnow.txt", "a") as f: f.write("\n".join(d["urlList"]) + "\n")
except Exception as ex: print("indexnow hata", ex)
