import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open("cb3_geom.json",encoding="utf-8"))
by=collections.defaultdict(list); seen=set()
for p in G["pads"]:
    k=(p["des"],p["num"])
    if k in seen: continue
    seen.add(k)
    if p["net"]: by[p["net"]].append(f'{p["des"]}.{p["num"]}')
want=["12V_IN","5V","3V3","GND","USB_DP","USB_DM","USB_VBUS","USB_CC1","USB_CC2","CH340_V3","CH340_TXD","CH340_RXD","RRX1","RTX1"]
for n in sorted(by):
    if n in want or any(k.startswith("J_") for k in by[n]) or "D_USB" in by[n]:
        print(f"{n:10s}: {' '.join(sorted(by[n]))}")
