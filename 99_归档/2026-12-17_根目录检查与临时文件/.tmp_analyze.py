# -*- coding: utf-8 -*-
import json, sys, math
from collections import defaultdict, Counter
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(r'E:\比赛\挑战杯\.tmp_eda_inspect.out.json', encoding='utf-8'))
data = d['result']['data']
pads = data['pads']; vias = data['vias']; lines = data['lines']; comps = data['components']
comps_by_id = {}
for c in comps:
    for p in c.get('pads', []):
        comps_by_id[p['primitiveId']] = c.get('designator')
# pad info
print('pad types:', Counter(str(p.get('pad', [None])[0]) for p in pads))
print('pad layers:', Counter(p.get('layer') for p in pads))
print('pad types (SMD/TH):', Counter(p.get('padType') for p in pads))
print('line layers:', Counter(l.get('layer') for l in lines))
print('line widths:', Counter(l.get('lineWidth') for l in lines))
print('via count', len(vias), 'diameters', Counter((v.get('diameter'),v.get('holeDiameter')) for v in vias))
print('line lengths sum', sum(math.hypot(l['endX']-l['startX'], l['endY']-l['startY']) for l in lines))

# Print pads for 3V3 and MUX_S0 with positions
for net in ['3V3','MUX_S0']:
    print('\n=== NET', net, '===')
    print('pads:')
    for p in pads:
        if p.get('net') == net:
            print(' ', comps_by_id.get(p['primitiveId']), p.get('padNumber'), 'pos', round(p['x'],1), round(p['y'],1), 'layer', p.get('layer'), 'pad', p.get('pad'), 'rot', p.get('rotation'), 'pid', p.get('primitiveId'))
    print('vias:')
    for v in vias:
        if v.get('net') == net:
            print(' ', round(v['x'],1), round(v['y'],1), v.get('primitiveId'))
    print('lines:')
    for l in lines:
        if l.get('net') == net:
            print(' ', l.get('layer'), round(l['startX'],1), round(l['startY'],1), '->', round(l['endX'],1), round(l['endY'],1), 'w', l.get('lineWidth'), l.get('primitiveId'))
