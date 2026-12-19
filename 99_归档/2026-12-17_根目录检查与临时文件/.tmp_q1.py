import json
D=json.load(open(r'E:\比赛\挑战杯\.tmp_pcb_data.json',encoding='utf-8-sig'))
for net in ['3V3','MUX_S0']:
    print('==== NET',net)
    print('PADS:')
    for p in D['pads']:
        if p['net']==net: print(' ',p['id'],p['num'],round(p['x'],1),round(p['y'],1),'L',p['layer'],p['pad'],p['hole'])
    print('VIAS:')
    for v in D['vias']:
        if v['net']==net: print(' ',v['id'],round(v['x'],1),round(v['y'],1))
    print('LINES:')
    for l in D['lines']:
        if l['net']==net: print(f"  {l['id']} L{l['layer']} ({l['x1']:.1f},{l['y1']:.1f})->({l['x2']:.1f},{l['y2']:.1f}) w{l['w']}")
print('==== U4 pads')
u4=[c for c in D['comps'] if c['des']=='U4'][0]
print(u4)
mp={p['id']:p for p in D['pads']}
for q in u4['pads']:
    p=mp.get(q['id'])
    print(q['num'],q['net'],(round(p['x'],1),round(p['y'],1)) if p else None, p['pad'] if p else '')

