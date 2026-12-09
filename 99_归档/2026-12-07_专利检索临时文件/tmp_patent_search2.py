# -*- coding: utf-8 -*-
import json, re, time, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8', 'ignore')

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
    ('K', '"匀光棒" "固定" "弹性"'),
    ('L', '"照明支管"'),
    ('M', '"同轴照明" "镜筒" "光源"'),
    ('N', '"匀光棒" "压紧" "LED"'),
    ('O', '"同轴照明器"'),
    ('P', '"匀光棒" "顶丝"'),
    ('Q', '"散热压盖" "LED"'),
    ('R', '"聚四氟乙烯" "积分腔"'),
    ('S', '"light pipe" hexagonal homogenizer microscope'),
    ('T', '"homogenizing rod" microscope illumination mount'),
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

with open(r'E:\比赛\挑战杯\tmp_patent_out2.txt', 'w', encoding='utf-8') as f:
    f.write("\n".join(lines))
print("done")
