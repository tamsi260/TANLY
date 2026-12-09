import json, math
from collections import Counter, defaultdict
D = json.load(open(r"E:\比赛\挑战杯\_tmp_epro2\full_dump.json", encoding="utf-8-sig"))
L = D["lines"]; V = D["vias"]; C = D["comps"]
CX, CY, RAD = 2000.0, 2000.0, 787.4

print("tracks by layer:", Counter(l["layer"] for l in L))
print("track width histogram:", Counter(l["w"] for l in L))
print("vias:", Counter((v["hole"], v["pad"]) for v in V))
print("vias by net:", Counter(v["net"] for v in V))
print("track len per net (mil):")
tot = defaultdict(float)
for l in L: tot[l["net"]] += math.hypot(l["x2"]-l["x1"], l["y2"]-l["y1"])
for k, v in sorted(tot.items(), key=lambda kv: -kv[1]):
    print(f"   {k}: {v:.0f}")

# pads outside board circle
print("\n=== PADS OVERLAPPING BOARD EDGE ===")
for c in C:
    for p in c["pins"]:
        sh = p["shape"]; w, h = sh[1], sh[2]
        a = math.radians(p["rot"]); ca, sa = math.cos(a), math.sin(a)
        ex = abs(ca)*w/2 + abs(sa)*h/2
        ey = abs(sa)*w/2 + abs(ca)*h/2
        rmax = None; worst = None
        for dx in (-ex, ex):
            for dy in (-ey, ey):
                px, py = p["x"]+dx, p["y"]+dy
                r = math.hypot(px-CX, py-CY)
                if rmax is None or r > rmax: rmax = r; worst = (px, py)
        if rmax > RAD:
            print(f"  {c['des']}.{p['num']} net={p['net'] or '(none)'} center=({p['x']:.1f},{p['y']:.1f}) corner=({worst[0]:.1f},{worst[1]:.1f}) r={rmax:.1f}  outside by {rmax-RAD:.1f} mil ({(rmax-RAD)*0.0254:.2f} mm)")

# tracks crossing board edge
print("\n=== TRACKS CROSSING/APPROACHING BOARD EDGE ===")
mind = 999
for l in L:
    for t in [i/20 for i in range(21)]:
        x = l["x1"]+(l["x2"]-l["x1"])*t; y = l["y1"]+(l["y2"]-l["y1"])*t
        d = RAD - math.hypot(x-CX, y-CY) - l["w"]/2
        if d < 20:
            print(f"  {l['net']} layer {l['layer']} w{l['w']} gap {d:.1f} mil at ({x:.0f},{y:.0f})")

# LED positions and channel mapping
print("\n=== LED MAP ===")
for c in C:
    if c["des"].startswith("D"):
        r = math.hypot(c["x"]-CX, c["y"]-CY)
        ang = math.degrees(math.atan2(c["y"]-CY, c["x"]-CX)) % 360
        nets = {p["num"]: p["net"] for p in c["pins"]}
        print(f"  {c['des']}: r={r:.1f} ang={ang:.1f} pad1={nets.get('1')} pad2={nets.get('2')} pad3={nets.get('3')}")

# silk texts / other objects on layer 3 near pads
