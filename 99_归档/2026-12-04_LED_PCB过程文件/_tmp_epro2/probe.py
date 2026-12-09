import json
D = json.load(open(r"E:\比赛\挑战杯\_tmp_epro2\full_dump.json", encoding="utf-8-sig"))
lines={l["id"]:l for l in D["lines"]}
vias={i+1:v for i,v in enumerate(D["vias"])}
pads={}
for c in D["comps"]:
    for p in c["pins"]:
        pads[f"{c['des']}.{p['num']}"]=(c,p)

for tid in ["e21da1","8e4f7b","7a46b3","361ded","f929ab","0c8fa5"]:
    for k in lines:
        if k.startswith(tid):
            print("TRACK",k,lines[k])
print("J1 pads:")
for n in range(1,11):
    c,p=pads[f"J1.{n}"]
    print(f"  J1.{n} net={p['net']:8s} x={p['x']} y={p['y']} rot={p['rot']} shape={p['shape']}")
print("D6.1:", pads["D6.1"][1])
print("D2.1:", pads["D2.1"][1])
print("via68:", vias[68])
print("via97:", vias[97])
