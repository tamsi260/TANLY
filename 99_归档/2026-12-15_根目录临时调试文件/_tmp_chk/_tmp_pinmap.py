import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
by=collections.defaultdict(list)
for q in G["pads"]:
    by[q["des"]].append((q["num"],q["net"],q["layer"],round(q["x"],0),round(q["y"],0)))
for d in ["U1","U2","U3","U4","U5","U6","U7","D_USB","Q1","J_USB","J_PWR","J_TRIG","J_EXP1","J_EXP2","J_MCU_L","J_MCU_R","J_LED"]:
    print(f"{d}: " + " ".join(f"{n}:{net or 'NC'}{'@L'+str(l) if l!=1 else ''}" for n,net,l,x,y in sorted(by[d],key=lambda z:(int(z[0]) if z[0].isdigit() else 999, z[0]))))
