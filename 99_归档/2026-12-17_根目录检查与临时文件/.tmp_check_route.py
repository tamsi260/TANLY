# -*- coding: utf-8 -*-
import json, math, sys
sys.stdout.reconfigure(encoding='utf-8')
D = json.load(open(r'E:\比赛\挑战杯\.tmp_pcb_data.json', encoding='utf-8-sig'))
CLR = 6.0
NETS = {'3V3': [], 'MUX_S0': []}

def pad_poly(p):
    px, py = p['x'], p['y']; rot = math.radians(p.get('rot', 0) or 0)
    sh = p['pad']; typ = sh[0]
    if typ == 'POLYGON':
        nums = [v for v in sh[1] if isinstance(v, (int, float))]
        return list(zip(nums[0::2], nums[1::2]))
    w = float(sh[1]); h = float(sh[2])
    c, s = math.cos(rot), math.sin(rot)
    if typ == 'ELLIPSE':
        pts = []
        for k in range(48):
            a = 2*math.pi*k/48
            ex, ey = w/2*math.cos(a), h/2*math.sin(a)
            pts.append((px+ex*c-ey*s, py+ex*s+ey*c))
        return pts
    corners = [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    return [(px+ux*c-uy*s, py+ux*s+uy*c) for ux,uy in corners]

# Build obstacle lists: (kind, net, geom, label, layer)
obstacles = []
for p in D['pads']:
    poly = pad_poly(p)
    layers = [1, 2] if p['layer'] == 12 else [p['layer']]
    for L in layers:
        obstacles.append(('poly', p['net'], poly, f"pad {p['num']}@{p['x']:.1f},{p['y']:.1f}", L))
for v in D['vias']:
    for L in (1, 2):
        obstacles.append(('via', v['net'], (v['x'], v['y'], v['d']/2), f"via {v['id']}@{v['x']:.1f},{v['y']:.1f}", L))
for l in D['lines']:
    obstacles.append(('seg', l['net'], (l['x1'],l['y1'],l['x2'],l['y2'],l['w']/2), f"line {l['id']} {l['net']}", l['layer']))

# geometry helpers
def seg_seg_dist(a, b):
    # closest distance between segment a=(ax,ay,bx,by) and b=(cx,cy,dx,dy)
    ax, ay, bx, by = a
    cx, cy, dx, dy = b
    def pt_seg(px, py, x1, y1, x2, y2):
        vx, vy = x2-x1, y2-y1
        wx, wy = px-x1, py-y1
        c1 = vx*wx + vy*wy
        if c1 <= 0: return math.hypot(px-x1, py-y1)
        c2 = vx*vx + vy*vy
        if c2 <= c1: return math.hypot(px-x2, py-y2)
        t = c1/c2
        return math.hypot(px-(x1+t*vx), py-(y1+t*vy))
    # check intersection
    def cross(ox,oy,ax,ay,bx,by): return (ax-ox)*(by-oy)-(ay-oy)*(bx-ox)
    d1=cross(ax,ay,bx,by,cx,cy); d2=cross(ax,ay,bx,by,dx,dy)
    d3=cross(cx,cy,dx,dy,ax,ay); d4=cross(cx,cy,dx,dy,bx,by)
    if ((d1>0 and d2<0) or (d1<0 and d2>0)) and ((d3>0 and d4<0) or (d3<0 and d4>0)):
        return 0.0
    return min(pt_seg(ax,ay,cx,cy,dx,dy), pt_seg(bx,by,cx,cy,dx,dy),
               pt_seg(cx,cy,ax,ay,bx,by), pt_seg(dx,dy,ax,ay,bx,by))

def seg_poly_dist(seg, poly):
    # returns min distance, 0 if intersects
    ax, ay, bx, by = seg
    n = len(poly)
    # point in polygon test (ray)
    def inside(px, py):
        c = False
        j = n-1
        for i in range(n):
            xi, yi = poly[i]; xj, yj = poly[j]
            if ((yi > py) != (yj > py)) and (px < (xj-xi)*(py-yi)/(yj-yi)+xi):
                c = not c
            j = i
        return c
    if inside(ax, ay) or inside(bx, by): return 0.0
    best = 1e9
    for i in range(n):
        p1 = poly[i]; p2 = poly[(i+1) % n]
        ds = seg_seg_dist(seg, (p1[0], p1[1], p2[0], p2[1]))
        if ds < best: best = ds
    return best

def check(net, layer, seg, width=10.0):
    half = width/2
    ax, ay, bx, by = seg
    worst = []
    for kind, onet, geom, label, olayer in obstacles:
        if olayer != layer: continue
        if onet == net: continue
        if kind == 'poly':
            d = seg_poly_dist(seg, geom) - half
        elif kind == 'via':
            vx, vy, r = geom
            # dist point-seg
            def pt_seg(px,py,x1,y1,x2,y2):
                vx_,vy_=x2-x1,y2-y1; wx,wy=px-x1,py-y1
                c1=vx_*wx+vy_*wy
                if c1<=0: return math.hypot(px-x1,py-y1)
                c2=vx_*vx_+vy_*vy
                if c2<=c1: return math.hypot(px-x2,py-y2)
                t=c1/c2
                return math.hypot(px-(x1+t*vx_),py-(y1+t*vy_))
            d = pt_seg(vx,vy,ax,ay,bx,by) - r - half
        else:
            cx, cy, dx, dy, orad = geom
            d = seg_seg_dist(seg, (cx,cy,dx,dy)) - orad - half
        if d < CLR:
            worst.append((d, label, onet, kind))
    worst.sort()
    return worst

def check_via(net, x, y, dia=24.0):
    r = dia/2
    worst = []
    for kind, onet, geom, label, olayer in obstacles:
        if onet == net: continue
        if kind == 'poly':
            # point to poly dist
            d = seg_poly_dist((x,y,x,y), geom) - r
        elif kind == 'via':
            vx, vy, rr = geom
            d = math.hypot(x-vx, y-vy) - rr - r
        else:
            cx, cy, dx, dy, orad = geom
            # point-seg
            def pt_seg(px,py,x1,y1,x2,y2):
                vx_,vy_=x2-x1,y2-y1; wx,wy=px-x1,py-y1
                c1=vx_*wx+vy_*wy
                if c1<=0: return math.hypot(px-x1,py-y1)
                c2=vx_*vx_+vy_*vy
                if c2<=c1: return math.hypot(px-x2,py-y2)
                t=c1/c2
                return math.hypot(px-(x1+t*vx_),py-(y1+t*vy_))
            d = pt_seg(x,y,cx,cy,dx,dy) - orad - r
        if d < CLR:
            worst.append((d, label, onet, kind))
    worst.sort()
    return worst

routes = json.load(open(r'E:\比赛\挑战杯\.tmp_candidate_routes.json', encoding='utf-8-sig'))
for rname, r in routes.items():
    net = r['net']; layer = r['layer']; width = r.get('width', 10)
    print(f'=== {rname} net={net} layer={layer} width={width}')
    for i, seg in enumerate(r['segments']):
        bad = check(net, layer, seg, width)
        print(f' seg{i} {seg}: min clearance issues={len(bad)}')
        for d, label, onet, kind in bad[:6]:
            print(f'    {d:.2f}mil (need {CLR}) {label} [{onet}]')
    for v in r.get('vias', []):
        bad = check_via(net, v[0], v[1], v[2] if len(v) > 2 else 24)
        print(f' via {v}: clearance issues={len(bad)}')
        for d, label, onet, kind in bad[:6]:
            print(f'    {d:.2f}mil (need {CLR}) {label} [{onet}]')
