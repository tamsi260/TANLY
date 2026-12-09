# -*- coding: utf-8 -*-
import re, time, urllib.request, html

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8', 'ignore')

def clean(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s)
    return s.strip()

def section(h, name):
    m = re.search(r'<section[^>]*itemprop="%s"[^>]*>(.*?)</section>' % name, h, re.S)
    return clean(m.group(1)) if m else ''

PATS = ['CN112034578A', 'CN116931384A', 'CN214704189U', 'CN204989612U', 'CN116338926A', 'CN111427226B']

out = []
for pid in PATS:
    try:
        h = get(f'https://patents.google.com/patent/{pid}/zh')
        title = section(h, 'title') or ''
        ab = section(h, 'abstract')
        cl = section(h, 'claims')
        out.append(f"===== {pid} =====")
        out.append("TITLE: " + title)
        out.append("ABSTRACT: " + ab[:600])
        out.append("CLAIMS: " + cl[:2200])
        out.append("")
    except Exception as e:
        out.append(f"===== {pid} ERROR {e}")
    time.sleep(1)

with open(r'E:\比赛\挑战杯\tmp_patent_detail.txt', 'w', encoding='utf-8') as f:
    f.write("\n".join(out))
print("ok")
