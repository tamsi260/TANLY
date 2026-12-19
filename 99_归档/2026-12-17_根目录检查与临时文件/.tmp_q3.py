import json,sys,math
sys.stdout.reconfigure(encoding='utf-8')
D=json.load(open(r'E:\比赛\挑战杯\.tmp_pcb_data.json',encoding='utf-8-sig'))
X0,X1,Y0,Y1=1400,2380,1400,2150
def near(x,y): return X0<=x<=X1 and Y0<=y<=Y1
print('--- PADS in region')
for p in D['pads']:
    if near(p['x'],p['y']): print(' ',p['num'],p['net'],round(p['x'],1),round(p['y'],1),'L',p['layer'],p['pad'])
print('--- VIAS in region +-50')
for v in D['vias']:
    if X0-50<=v['x']<=X1+50 and Y0-50<=v['y']<=Y1+50: print(' ',v['id'],v['net'],round(v['x'],1),round(v['y'],1))
print('--- LINES intersecting region')
def seg_intersects(l):
    # sample along segment
    for t in [i/20 for i in range(21)]:
        x=l['x1']+(l['x2']-l['x1'])*t; y=l['y1']+(l['y2']-l['y1'])*t
        if near(x,y): return True
    return False
for l in D['lines']:
    if seg_intersects(l): print(f"  {l['net']} L{l['layer']} ({l['x1']:.1f},{l['y1']:.1f})->({l['x2']:.1f},{l['y2']:.1f}) w{l['w']}")
