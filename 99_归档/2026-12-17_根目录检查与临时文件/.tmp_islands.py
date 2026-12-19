# -*- coding: utf-8 -*-
import json, sys, math
from collections import defaultdict
sys.stdout.reconfigure(encoding='utf-8')
d = json.load(open(r'E:\比赛\挑战杯\.tmp_eda_inspect.out.json', encoding='utf-8'))
data = d['result']['data']
pads = data['pads']; vias = data['vias']; lines = data['lines']
comps = data['components']
# map component pad primitive ids to designator
pad_owner = {}
for c in comps:
    for p in c.get('pads', []):
        # pads in component have short ids like e7; full pad primitiveId = component primitiveId prefix + short id
        pid = c.get('primitiveId', '')
        pad_owner[pid + p['primitiveId']] = (c.get('designator'), p.get('padNumber'))
        # also try matches
        for p2 in pads:
            pass
# Build lookup by matching suffix: pad.primitiveId endswith component pad short id and net/padNumber match
for p in pads:
    if p['primitiveId'] in pad_owner: continue
    for c in comps:
        for cp in c.get('pads', []):
            if cp.get('padNumber') == p.get('padNumber') and cp.get('net') == p.get('net'):
                if p['primitiveId'].startswith(c.get('primitiveId', '')) or True:
                    # check suffix digits/letters after prefix
                    pass
# Simpler: group pads by net & padNumber & owner from component data's pad net + component position? We'll just list pads with positions and component info via component pad primitiveId suffix.
# Create mapping primitiveId->comp by finding pad whose primitiveId starts with component primitiveId and ends with cp id
for p in pads:
    pid = p['primitiveId']
    found = None
    for c in comps:
        cpid = c.get('primitiveId','')
        if pid.startswith(cpid):
            for cp in c.get('pads', []):
                if pid == cpid + cp.get('primitiveId',''):
                    found = (c.get('designator'), cp.get('padNumber'))
                    break
        if found: break
    pad_owner[pid] = found
# fallback suffix
for p in pads:
    if p['primitiveId'] not in pad_owner or pad_owner[p['primitiveId']] is None:
        for c in comps:
            for cp in c.get('pads', []):
                if p['primitiveId'].endswith(cp.get('primitiveId','')) and cp.get('padNumber')==p.get('padNumber'):
                    pad_owner[p['primitiveId']] = (c.get('designator'), p.get('padNumber'))
                    break

class DSU:
    def __init__(self): self.p={}
    def add(self,x): self.p.setdefault(x,x)
    def find(self,x):
        while self.p[x]!=x:
            self.p[x]=self.p[self.p[x]]; x=self.p[x]
        return x
    def union(self,a,b):
        ra,rb=self.find(a),self.find(b)
        if ra!=rb: self.p[rb]=ra

def pad_shape_contains(p, x, y, margin=0.0):
    # oriented pad; approximate with ellipse/rect/oval bounds
    px,py=p['x'],p['y']; rot=math.radians(p.get('rotation',0) or 0)
    dx,dy=x-px,y-py
    # rotate point into pad local frame (inverse rotation)
    lx=dx*math.cos(rot)+dy*math.sin(rot)
    ly=-dx*math.sin(rot)+dy*math.cos(rot)
    sh=p.get('pad',['RECT',0,0])
    typ=sh[0]
    if typ == 'POLYGON':
        flat=sh[1]
        nums=[v for v in flat if isinstance(v,(int,float))]
        pts=list(zip(nums[0::2], nums[1::2]))
        # polygon coords are absolute; transform into pad-local frame
        lpts=[]
        for (qx,qy) in pts:
            ddx, ddy = qx-px, qy-py
            lpts.append((ddx*math.cos(rot)+ddy*math.sin(rot), -ddx*math.sin(rot)+ddy*math.cos(rot)))
        # point-in-polygon (ray casting) with margin expand by scaling around centroid (approx)
        cx0=sum(q[0] for q in lpts)/len(lpts); cy0=sum(q[1] for q in lpts)/len(lpts)
        # bbox test quick
        minx=min(q[0] for q in lpts)-margin; maxx=max(q[0] for q in lpts)+margin
        miny=min(q[1] for q in lpts)-margin; maxy=max(q[1] for q in lpts)+margin
        if not (minx <= lx <= maxx and miny <= ly <= maxy): return False
        inside=False; n=len(lpts); j=n-1
        for i in range(n):
            xi,yi=lpts[i]; xj,yj=lpts[j]
            if ((yi>ly)!=(yj>ly)) and (lx < (xj-xi)*(ly-yi)/(yj-yi)+xi):
                inside = not inside
            j=i
        return inside
    w=float(sh[1]); h=float(sh[2])
    # Heuristic: for RECT in EasyEDA, [RECT,w,h,corner] w along x in pad frame; rotation applies.
    if typ in ('RECT','OVAL'):
        return abs(lx) <= w/2 + margin and abs(ly) <= h/2 + margin
    if typ == 'ELLIPSE':
        a=w/2+margin; b=h/2+margin
        return (lx/a)**2+(ly/b)**2 <= 1.0
    if typ == 'POLYGON':
        return abs(lx) <= w/2 + margin and abs(ly) <= h/2 + margin
    return abs(lx) <= w/2 + margin and abs(ly) <= h/2 + margin

def seg_point_dist(ax,ay,bx,by,px,py):
    vx,vy=bx-ax,by-ay; wx,wy=px-ax,py-ay
    L2=vx*vx+vy*vy
    t=0.0 if L2==0 else max(0.0,min(1.0,(wx*vx+wy*vy)/L2))
    cx,cy=ax+t*vx,ay+t*vy
    return math.hypot(px-cx,py-cy)

# per net connectivity
by_net=defaultdict(lambda: {'pads':[], 'vias':[], 'lines':[]})
for p in pads:
    if p.get('net'): by_net[p['net']]['pads'].append(p)
for v in vias:
    if v.get('net'): by_net[v['net']]['vias'].append(v)
for l in lines:
    if l.get('net'): by_net[l['net']]['lines'].append(l)

def analyze(net, verbose=False):
    D=by_net[net]; dsu=DSU()
    # nodes: ('P', pid), ('V', pid), ('L', pid, end)
    line_nodes=[]
    for l in D['lines']:
        n0=('L', l['primitiveId'], 0); n1=('L', l['primitiveId'], 1)
        dsu.add(n0); dsu.add(n1); dsu.union(n0,n1)
        line_nodes.append((l,n0,n1))
    for v in D['vias']:
        n=('V',v['primitiveId']); dsu.add(n)
    for p in D['pads']:
        n=('P',p['primitiveId']); dsu.add(n)
    # connect line endpoints to pads/vias
    for l,n0,n1 in line_nodes:
        w=(l.get('lineWidth') or 0)/2
        for end_i,(x,y) in ((0,(l['startX'],l['startY'])),(1,(l['endX'],l['endY']))):
            for p in D['pads']:
                if pad_shape_contains(p,x,y,w+0.01):
                    dsu.union(('L',l['primitiveId'],end_i), ('P',p['primitiveId']))
            for v in D['vias']:
                if math.hypot(x-v['x'],y-v['y']) <= (v.get('diameter') or 24)/2 + w:
                    dsu.union(('L',l['primitiveId'],end_i), ('V',v['primitiveId']))
    # line-line endpoints coincident
    ends=[]
    for l,n0,n1 in line_nodes:
        ends.append((n0,l['startX'],l['startY'],l))
        ends.append((n1,l['endX'],l['endY'],l))
    for i in range(len(ends)):
        n_i,x_i,y_i,l_i=ends[i]
        for j in range(i+1,len(ends)):
            n_j,x_j,y_j,l_j=ends[j]
            tol=((l_i.get('lineWidth') or 0)+(l_j.get('lineWidth') or 0))/2 + 0.01
            if abs(x_i-x_j)<=tol and abs(y_i-y_j)<=tol:
                dsu.union(n_i,n_j)
    # via touch pads
    for v in D['vias']:
        for p in D['pads']:
            if pad_shape_contains(p,v['x'],v['y'],(v.get('diameter') or 24)/2):
                dsu.union(('V',v['primitiveId']), ('P',p['primitiveId']))
    # pad-pad overlap (same net) - approximate
    for i in range(len(D['pads'])):
        for j in range(i+1,len(D['pads'])):
            p=D['pads'][i]; q=D['pads'][j]
            if pad_shape_contains(p,q['x'],q['y']) or pad_shape_contains(q,p['x'],p['y']):
                dsu.union(('P',p['primitiveId']),('P',q['primitiveId']))
    groups=defaultdict(list)
    for n in list(dsu.p):
        groups[dsu.find(n)].append(n)
    # describe each island with pads (owner) and count lines/vias
    desc=[]
    for root, nodes in groups.items():
        ps=[n for n in nodes if n[0]=='P']; vs=[n for n in nodes if n[0]=='V']; ls=set(n[1] for n in nodes if n[0]=='L')
        if not ps and not vs and not ls: continue
        desc.append((len(ps),len(vs),len(ls),[pad_owner.get(n[1]) or n[1] for n in ps][:12]))
    desc.sort(key=lambda t:(-t[0]-t[1]-t[2]))
    if verbose or len(desc)>1:
        print(f'NET {net}: pads={len(D["pads"])} vias={len(D["vias"])} lines={len(D["lines"])} -> islands={len(desc)}')
        for g in desc:
            print('   island: pads=%d vias=%d lines=%d owners=%s'%(g[0],g[1],g[2],g[3]))
    return desc

multi=[]
for net in sorted(by_net.keys()):
    desc=analyze(net, verbose=False)
    if len(desc)>1:
        multi.append((net,len(desc),len(by_net[net]['pads']),len(by_net[net]['vias']),len(by_net[net]['lines'])))
print('\nNets with >1 island (geometric approx):')
for m in multi: print(' ',m)
