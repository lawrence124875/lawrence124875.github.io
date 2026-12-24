#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing, Naver, Yandex, Seznam ...) which pages changed.

Run after deploy. Submits sitemap URLs whose <lastmod> is within the last 2 days,
or every URL when the commit message contains [indexnow-all].
Key file: /c388c2f982b268ce641bd18a704724ea.txt at the site root (published by build.py as a root file).
"""
import datetime as dt
import glob
import json
import os
import re
import sys
import urllib.request

HOST = "lawrence124875.github.io"
KEY = "c388c2f982b268ce641bd18a704724ea"
ENDPOINTS = ["https://api.indexnow.org/indexnow", "https://searchadvisor.naver.com/indexnow"]

xml = "".join(open(f, encoding="utf-8").read() for f in sorted(glob.glob("_site/sitemap-*.xml")))
entries = re.findall(r"<url>\s*<loc>([^<]+)</loc>(?:\s*<lastmod>([^<]+)</lastmod>)?", xml)
send_all = "[indexnow-all]" in os.environ.get("COMMIT_MESSAGE", "")
cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)
urls = [loc for loc, last in entries
        if send_all or (last and dt.datetime.fromisoformat(last) >= cutoff)]
print(f"{len(urls)} of {len(entries)} URLs to submit (all={send_all})")
if not urls:
    sys.exit(0)
body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt",
                   "urlList": urls[:10000]}).encode()
for ep in ENDPOINTS:
    req = urllib.request.Request(ep, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(ep, r.status)
    except urllib.error.HTTPError as e:
        print(ep, e.code, e.read()[:200])
