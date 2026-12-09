import json, math, sys
from collections import defaultdict

D = json.load(open(r"E:\比赛\挑战杯\_tmp_epro2\full_dump.json", encoding="utf-8-sig"))
CX, CY, RAD = 2000.0, 2000.0, 787.4
lines = D["lines"]; vias = D["vias"]; comps = D["comps"]

# ---------- pad geometry ----------
def pad_rect(p):
    sh = p["shape"]; w, h = sh[1], sh[2]
    a = math.radians(p["rot"]); c, s = math.cos(a), math.sin(a)
    ex = abs(c) * w / 2 + abs(s) * h / 2
    ey = abs(s) * w / 2 + abs(c) * h / 2
    return (p["x"] - ex, p["y"] - ey, p["x"] + ex, p["y"] + ey), ex, ey

pads = []
for c in comps:
    for p in c["pins"]:
        r, ex, ey = pad_rect(p)
        pads.append(dict(net=p["net"], x=p["x"], y=p["y"], ex=ex, ey=ey, rect=r,
                         des=c["des"], num=p["num"], layer=p["layer"]))

# ---------- connectivity (union-find) ----------
par = {}
def find(a):
    par.setdefault(a, a)
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb: par[ra] = rb

TOL = 3.0
nodes = []   # (kind, net, x, y, layer, id)
for i, l in enumerate(lines):
    nid = ("T", i); par.setdefault(nid, nid)
    nodes.append((nid, l["net"], l["layer"]))
for i, v in enumerate(vias):
    nid = ("V", i); par.setdefault(nid, nid)
    nodes.append((nid, v["net"], 3))
for i, p in enumerate(pads):
    nid = ("P", i); par.setdefault(nid, nid)
    nodes.append((nid, p["net"], p["layer"]))

by_net = defaultdict(list)
for k, (nid, net, lay) in enumerate(nodes):
    by_net[net].append(nid)

def seg_pt_dist(x1,y1,x2,y2,px,py):
    dx,dy = x2-x1, y2-y1
    L2 = dx*dx+dy*dy
    if L2 == 0: return math.hypot(px-x1, py-y1)
    t = max(0.0, min(1.0, ((px-x1)*dx + (py-y1)*dy)/L2))
    return math.hypot(px-(x1+t*dx), py-(y1+t*dy))

# connect tracks to each other via shared endpoints / overlapping
idx = {}
for i, l in enumerate(lines):
    idx[("T", i)] = ("L", l)
for i, v in enumerate(vias):
    idx[("V", i)] = ("V", v)
for i, p in enumerate(pads):
    idx[("P", i)] = ("P", p)

def pt_rect_dist(px, py, r):
    x0, y0, x1, y1 = r
    dx = max(x0 - px, 0, px - x1)
    dy = max(y0 - py, 0, py - y1)
    return math.hypot(dx, dy)

def seg_rect_dist(line, r):
    # sample + endpoint test: cheap and adequate for our tolerance
    x0, y0, x1, y1 = r
    xa, ya, xb, yb = line["x1"], line["y1"], line["x2"], line["y2"]
    for t in [i / 24 for i in range(25)]:
        px, py = xa + (xb - xa) * t, ya + (yb - ya) * t
        if pt_rect_dist(px, py, r) <= TOL: return True
    return False

def touches(a, b):
    ka, da = idx[a]; kb, db = idx[b]
    if {ka, kb} == {"L", "P"}:
        if ka == "P": da, db, ka, kb = db, da, kb, ka
        if da["layer"] != db["layer"]: return False
        return seg_rect_dist(da, (db["x"]-db["ex"], db["y"]-db["ey"], db["x"]+db["ex"], db["y"]+db["ey"]))
    if ka == "L" and kb == "L":
        # endpoint proximity or collinear overlap (same layer)
        if da["layer"] != db["layer"]: return False
        for (x1,y1,x2,y2) in [(da["x1"],da["y1"],da["x2"],da["y2"])]:
            for (px,py) in [(db["x1"],db["y1"]),(db["x2"],db["y2"])]:
                if seg_pt_dist(x1,y1,x2,y2,px,py) <= TOL: return True
                if seg_pt_dist(db["x1"],db["y1"],db["x2"],db["y2"],x1,y1) <= TOL: return True
        return False
    if ka == "V" and kb == "V":
        return math.hypot(da["x"]-db["x"], da["y"]-db["y"]) <= (da["pad"]+db["pad"])/2 + TOL
    if ka == "V" or kb == "V":
        v = da if ka == "V" else db
        o = db if ka == "V" else da
        ko = kb if ka == "V" else ka
        if ko == "L":
            return seg_pt_dist(o["x1"],o["y1"],o["x2"],o["y2"], v["x"], v["y"]) <= v["pad"]/2 + TOL
        else:
            return abs(o["x"]-v["x"]) <= o["ex"] + TOL and abs(o["y"]-v["y"]) <= o["ey"] + TOL
    # pad-pad
    return (abs(da["x"]-db["x"]) <= da["ex"]+db["ex"]+TOL) and (abs(da["y"]-db["y"]) <= da["ey"]+db["ey"]+TOL)

# spatial bucketing for efficiency
import collections
CELL = 60.0
grid = collections.defaultdict(list)
def bb(nid):
    k, d = idx[nid]
    if k == "L":
        return min(d["x1"],d["x2"]), min(d["y1"],d["y2"]), max(d["x1"],d["x2"]), max(d["y1"],d["y2"])
    if k == "V":
        return d["x"]-d["pad"]/2, d["y"]-d["pad"]/2, d["x"]+d["pad"]/2, d["y"]+d["pad"]/2
    return d["x"]-d["ex"], d["y"]-d["ey"], d["x"]+d["ex"], d["y"]+d["ey"]

for net, ids in by_net.items():
    for nid in ids:
        x0,y0,x1,y1 = bb(nid)
        for gx in range(int(x0//CELL)-1, int(x1//CELL)+2):
            for gy in range(int(y0//CELL)-1, int(y1//CELL)+2):
                grid[(net,gx,gy)].append(nid)

seen = set()
for (net,gx,gy), ids in grid.items():
    for i in range(len(ids)):
        for j in range(i+1, len(ids)):
            a, b = ids[i], ids[j]
            key = (a,b) if a<b else (b,a)
            if key in seen: continue
            seen.add(key)
            if find(a) == find(b): continue
            if touches(a,b): union(a,b)

# report islands
islands = defaultdict(lambda: defaultdict(list))
for nid, net, lay in nodes:
    islands[net][find(nid)].append(nid)

print("=== NET CONNECTIVITY ===")
bad_multi = 0
for net in sorted(islands):
    groups = islands[net]
    if net == "": continue
    if len(groups) > 1:
        bad_multi += 1
        print(f"  {net}: {len(groups)} separate islands")
        for g, ids in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:6]:
            kinds = collections.Counter(idx[i][0] for i in ids)
            padsdes = [f'{idx[i][1]["des"]}.{idx[i][1]["num"]}' for i in ids if idx[i][0]=="P"]
            print(f"      island size {len(ids)} {dict(kinds)} pads={padsdes}")
print("nets with >1 island:", bad_multi)

# nets where a component pad is not connected at all
print()
print("=== ISOLATED PADS (no copper attached) ===")
for i, p in enumerate(pads):
    nid = ("P", i)
    g = find(nid)
    mates = [x for x in islands[p["net"]][g] if x != nid]
    if not mates and p["net"]:
        print(f"  {p['des']}.{p['num']} net={p['net']} at ({p['x']:.1f},{p['y']:.1f})")

# dangling track endpoints: endpoint not near any other copper of same net
print()
print("=== DANGLING TRACK ENDPOINTS (>3 mil from any same-net copper) ===")
def near_copper(x, y, net, exclude):
    for nid, nnet, lay in nodes:
        if nnet != net or nid == exclude: continue
        k, d = idx[nid]
        if k == "L":
            if seg_pt_dist(d["x1"],d["y1"],d["x2"],d["y2"],x,y) <= TOL: return True
        elif k == "V":
            if math.hypot(d["x"]-x, d["y"]-y) <= d["pad"]/2 + TOL: return True
        else:
            if abs(d["x"]-x) <= d["ex"]+TOL and abs(d["y"]-y) <= d["ey"]+TOL: return True
    return False
dang = []
for i, l in enumerate(lines):
    nid = ("T", i)
    for (x, y) in [(l["x1"], l["y1"]), (l["x2"], l["y2"])]:
        if not near_copper(x, y, l["net"], nid):
            dang.append((l["net"], round(x,1), round(y,1)))
print("dangling endpoints:", len(dang))
for d in dang[:20]:
    print("   ", d)
