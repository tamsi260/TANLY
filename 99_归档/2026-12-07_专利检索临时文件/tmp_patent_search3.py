# -*- coding: utf-8 -*-
import json, re, time, urllib.parse, urllib.request, html

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8', 'ignore')

def clean(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()

def search(q, num=8):
    inner = urllib.parse.urlencode({'q': q})
    url = 'https://patents.google.com/xhr/query?url=' + urllib.parse.quote(inner, safe='') + '&exp='
    data = json.loads(get(url))
    out = []
    for cl in data.get('results', {}).get('cluster', []):
        for item in cl.get('result', []):
            p = item.get('patent', {})
            out.append((p.get('publication_number'), p.get('publication_date'), p.get('assignee'),
                        (p.get('title') or '').strip()))
    return data.get('results', {}).get('total_num_results'), out[:num]

QUERIES = [
    ('U', '"多波长" "同轴照明"'),
    ('V', '"显微镜" "照明" "适配" "LED" "接口"'),
    ('W', '"导光棒" "O型圈"'),
    ('X', '"照明器" "显微镜" "LED" "散热"'),
    ('Y', '"超景深" "照明" "LED"'),
    ('Z', '"匀光棒" "全反射" "固定"'),
]

lines = []
for key, q in QUERIES:
    try:
        total, items = search(q)
        lines.append(f"[{key}] {q}  total={total}")
        for num, date, asg, title in items:
            lines.append(f"   {num} | {date} | {asg} | {title}")
    except Exception as e:
        lines.append(f"[{key}] ERROR {e}")
    time.sleep(0.8)

# details for recent close ones
def section(h, name):
    m = re.search(r'<section[^>]*itemprop="%s"[^>]*>(.*?)</section>' % name, h, re.S)
    return clean(m.group(1)) if m else ''

for pid in ['CN224720286U', 'CN215768616U']:
    try:
        h = get(f'https://patents.google.com/patent/{pid}/zh')
        lines.append(f"===== {pid} =====")
        lines.append("ABSTRACT: " + section(h, 'abstract')[:500])
        lines.append("CLAIMS: " + section(h, 'claims')[:1500])
    except Exception as e:
        lines.append(f"===== {pid} ERROR {e}")
    time.sleep(1)

with open(r'E:\比赛\挑战杯\tmp_patent_out3.txt', 'w', encoding='utf-8') as f:
    f.write("\n".join(lines))
print("ok")
