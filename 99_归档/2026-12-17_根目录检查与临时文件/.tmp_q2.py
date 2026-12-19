import json,sys
sys.stdout.reconfigure(encoding='utf-8')
D=json.load(open(r'E:\比赛\挑战杯\.tmp_pcb_data.json',encoding='utf-8-sig'))
mp={p['id']:p for p in D['pads']}
for des in ['J_MCU_L','J_MCU_R','U4','U3']:
    c=[c for c in D['comps'] if c['des']==des][0]
    print('==',des,'at',c['x'],c['y'],'rot',c['rot'])
    rows=[]
    for q in c['pads']:
        p=mp[c['id']+q['id']]
        rows.append((q['num'],q['net'],round(p['x'],1),round(p['y'],1)))
    for r in sorted(rows,key=lambda r:(r[2],r[3])): print('  pin',r[0],'net',r[1],'at',(r[2],r[3]))
