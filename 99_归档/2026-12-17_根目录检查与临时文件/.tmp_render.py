# -*- coding: utf-8 -*-
import json, sys, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle, Ellipse
from matplotlib.collections import LineCollection
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(r'E:\比赛\挑战杯\.tmp_eda_inspect.out.json', encoding='utf-8'))
data = d['result']['data']
pads = data['pads']; vias = data['vias']; lines = data['lines']; comps = data['components']
outline = data['polylines'][0]['polygon']['polygon']
# outline flat list
nums=[v for v in outline if isinstance(v,(int,float))]
opts=list(zip(nums[0::2], nums[1::2]))

# map pad owner
pad_owner={}
for c in comps:
    cpid=c.get('primitiveId','')
    for cp in c.get('pads',[]):
        pad_owner[cpid+cp.get('primitiveId','')]=(c.get('designator'), cp.get('padNumber'))

fig, ax = plt.subplots(figsize=(16, 12.8), dpi=130)
ax.set_aspect('equal')
# board outline
ax.add_patch(Polygon(opts, closed=True, fill=False, edgecolor='black', linewidth=1.2))

def add_pad(p, alpha=0.8):
    px,py=p['x'],p['y']; rot=math.radians(p.get('rotation',0) or 0)
    sh=p['pad']; typ=sh[0]
    color = '#b0b0b0' if p.get('layer')==12 else ('#d95f02' if p.get('layer')==1 else '#7570b3')
    if p.get('net')=='' : color='#888888'
    if typ=='POLYGON':
        nums=[v for v in sh[1] if isinstance(v,(int,float))]
        pts=list(zip(nums[0::2], nums[1::2]))
        ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor='#444', linewidth=0.2, alpha=alpha))
    else:
        w=float(sh[1]); h=float(sh[2])
        # rectangle/oval/ellipse rotated by rot, center px,py
        if typ=='ELLIPSE':
            e=Ellipse((px,py), w, h, angle=math.degrees(rot), facecolor=color, edgecolor='#444', linewidth=0.25, alpha=alpha)
            ax.add_patch(e)
        else:
            # rotated rectangle corner
            cx,cy=px,py
            c,s=math.cos(rot),math.sin(rot)
            corners=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
            pts=[(cx+x*c-y*s, cy+x*s+y*c) for x,y in corners]
            ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor='#444', linewidth=0.25, alpha=alpha))

for p in pads: add_pad(p, alpha=0.75)
# lines
segs_top=[]; segs_bot=[]
for l in lines:
    seg=[(l['startX'],l['startY']),(l['endX'],l['endY'])]
    (segs_top if l['layer']==1 else segs_bot).append(seg)
ax.add_collection(LineCollection(segs_bot, colors='blue', linewidths=1.1, alpha=0.75))
ax.add_collection(LineCollection(segs_top, colors='red', linewidths=1.1, alpha=0.75))
# vias
for v in vias:
    ax.add_patch(Circle((v['x'],v['y']), (v.get('diameter') or 24)/2, facecolor='green', edgecolor='black', linewidth=0.3, alpha=0.9))
# outline edge
ax.add_patch(Polygon(opts, closed=True, fill=False, edgecolor='black', linewidth=1.5))
# component designators
for c in comps:
    if c.get('designator'):
        ax.text(c['x'], c['y'], c['designator'], fontsize=5, color='#111', ha='center', va='center')
ax.autoscale_view()
ax.set_xticks([]); ax.set_yticks([])
ax.set_title('Board2 PCB2: top=red bottom=blue TH pad=gray SMD pad=orange/purple via=green')
plt.tight_layout()
plt.savefig(r'E:\比赛\挑战杯\.tmp_board.png', dpi=130)
print('saved')
