import json, math
D = json.load(open(r"E:\比赛\挑战杯\_tmp_epro2\full_dump.json", encoding="utf-8-sig"))
C = D["comps"]; CX, CY = 2000.0, 2000.0
print(f"{'des':4} {'rot':>7} {'x':>9} {'y':>9} {'p1':>10} {'p3':>10}  p1dir(deg)")
rows = []
for c in C:
    if not c["des"].startswith("D"):
        continue
    pins = {p["num"]: p for p in c["pins"]}
    p1, p3 = pins.get("1"), pins.get("3")
    ang1 = math.degrees(math.atan2(p1["y"] - c["y"], p1["x"] - c["x"]))
    ang3 = math.degrees(math.atan2(p3["y"] - c["y"], p3["x"] - c["x"]))
    print(f"{c['des']:4} {c['rot']:>7.1f} {c['x']:>9.2f} {c['y']:>9.2f} {p1['net']:>10} {p3['net']:>10}  {ang1:>7.1f} / {ang3:>7.1f}")
    rows.append((c["des"], c["rot"], p1["net"], p3["net"]))
print()
# group by channel
import re
for r in rows:
    print(r)
