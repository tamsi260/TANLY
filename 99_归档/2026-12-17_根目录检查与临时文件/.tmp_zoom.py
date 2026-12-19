# -*- coding: utf-8 -*-
import json, sys, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Ellipse
from matplotlib.collections import LineCollection
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(r'E:\比赛\挑战杯\.tmp_eda_inspect.out.json', encoding='utf-8'))
data = d['result']['data']
pads=data['pads']; vias=data['vias']; lines=data['lines']; comps=data['components']
def render(xmin,xmax,ymin,ymax,out,layers=(1,2),shownets=None):
    fig,ax=plt.subplots(figsize=(14,12),dpi=130); ax.set_aspect('equal')
    for p in pads:
        px,py=p['x'],p['y']
        if not (xmin<=px<=xmax and ymin<=py<=ymax): continue
        if p.get('layer')==12: color='#c8c8c8'
        elif p.get('layer')==1: color='#f0a050'
        else: color='#9090ff'
        typ=p['pad'][0]; sh=p['pad']
        if typ=='POLYGON':
            nums=[v for v in sh[1] if isinstance(v,(int,float))]; pts=list(zip(nums[0::2],nums[1::2]))
            ax.add_patch(Polygon(pts,closed=True,facecolor=color,edgecolor='#333',linewidth=0.3,alpha=0.8))
        else:
            w=float(sh[1]); h=float(sh[2])
            if typ=='ELLIPSE':
                ax.add_patch(Ellipse((px,py),w,h,angle=p.get('rotation',0),facecolor=color,edgecolor='#333',linewidth=0.3,alpha=0.8))
            else:
                rot=math.radians(p.get('rotation',0) or 0); c,s=math.cos(rot),math.sin(rot)
                corners=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
                pts=[(px+x*c-y*s,py+x*s+y*c) for x,y in corners]
                ax.add_patch(Polygon(pts,closed=True,facecolor=color,edgecolor='#333',linewidth=0.3,alpha=0.8))
    for l in lines:
        if l['layer'] not in layers: continue
        mx=(l['startX']+l['endX'])/2; my=(l['startY']+l['endY'])/2
        if not (xmin<=mx<=xmax and ymin<=my<=ymax): continue
        if shownets and l.get('net') not in shownets: continue
        col = 'red' if l['layer']==1 else 'blue'
        ax.plot([l['startX'],l['endX']],[l['startY'],l['endY']],color=col,linewidth=1.4,alpha=0.85)
        if l.get('net') in ('3V3','MUX_S0'):
            ax.text(mx,my,l.get('net'),fontsize=6,color='darkgreen')
    for v in vias:
        if not (xmin<=v['x']<=xmax and ymin<=v['y']<=ymax): continue
        ax.add_patch(Circle((v['x'],v['y']),v['diameter']/2,facecolor='green',edgecolor='black',linewidth=0.3))
        if v.get('net') in ('3V3','MUX_S0','MUX_S1','MUX_S2'):
            ax.text(v['x']+10,v['y'],v.get('net')+' via',fontsize=6,color='darkgreen')
    for c in comps:
        if xmin<=c['x']<=xmax and ymin<=c['y']<=ymax:
            ax.text(c['x'],c['y'],c.get('designator',''),fontsize=7,color='black',ha='center',va='center')
    for p in pads:
        if xmin<=p['x']<=xmax and ymin<=p['y']<=ymax and p.get('net') in ('3V3','MUX_S0'):
            ax.text(p['x'],p['y']+25,str(p.get('padNumber'))+':'+p.get('net'),fontsize=6,color='darkgreen',ha='center')
    ax.set_xlim(xmin,xmax); ax.set_ylim(ymin,ymax)
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout(); plt.savefig(out,dpi=130); plt.close()
    print('saved',out)
render(1100,2500,1250,2400,r'E:\比赛\挑战杯\.tmp_zoom.png')
