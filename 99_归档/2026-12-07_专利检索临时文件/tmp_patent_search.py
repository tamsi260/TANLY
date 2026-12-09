# -*- coding: utf-8 -*-
import json, time, urllib.parse, urllib.request, sys

QUERIES = [
    ('A', '"同轴照明" "显微镜" "LED"'),
    ('B', '"同轴照明" "匀光"'),
    ('C', '"匀光棒" "夹持"'),
    ('D', '"匀光棒" "O型圈"'),
    ('E', '"积分腔" "显微镜"'),
    ('F', '"同轴照明" "散热" "LED"'),
    ('G', '"显微镜" "照明" "抱箍"'),
    ('H', '"六角" "匀光棒" "石英"'),
    ('I', '"coaxial illumination" microscope "light guide" "heat sink"'),
    ('J', '"light guide" "O-ring" microscope illuminator'),
]

def run(q, num=8):
    inner = urllib.parse.urlencode({'q': q})
    url = 'https://patents.google.com/xhr/query?url=' + urllib.parse.quote(inner, safe='') + '&exp='
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode('utf-8'))
    out = []
    for cl in data.get('results', {}).get('cluster', []):
        for item in cl.get('result', []):
            p = item.get('patent', {})
            out.append({
                'num': p.get('publication_number'),
                'title': (p.get('title') or '').strip(),
                'assignee': p.get('assignee'),
                'date': p.get('publication_date'),
                'snippet': (p.get('snippet') or '').replace('<b>', '').replace('</b>', '')[:180],
            })
            if len(out) >= num:
                break
        if len(out) >= num:
            break
    return data.get('results', {}).get('total_num_results'), out

res = {}
for key, q in QUERIES:
    try:
        total, items = run(q)
        res[key] = {'q': q, 'total': total, 'items': items}
        print(f"[{key}] {q}  total={total}")
        for it in items:
            print(f"   {it['num']} | {it['date']} | {it['assignee']} | {it['title']}")
    except Exception as e:
        print(f"[{key}] ERROR {e}")
    time.sleep(1)

with open(r'E:\比赛\挑战杯\tmp_patent_search.json', 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
