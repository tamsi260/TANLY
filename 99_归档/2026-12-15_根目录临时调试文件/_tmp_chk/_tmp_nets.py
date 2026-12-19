import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
by=collections.defaultdict(list)
seen=set()
for p in G["pads"]:
    k=(p["des"],p["num"])
    if k in seen: continue
    seen.add(k)
    if p["net"]: by[p["net"]].append(f'{p["des"]}.{p["num"]}')
for n in sorted(by):
    if any(n.startswith(x) for x in ("CH","VREF","FB_","OPOUT","GATE","ISENSE","TRIG","MUX","I2C","USART","V_DAC")):
        print(f"{n:10s}: {' '.join(sorted(by[n]))}")
