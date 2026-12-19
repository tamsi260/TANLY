import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\LED驱动板-3.epru"
page=None; secs=collections.defaultdict(list)
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1] in "|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": page=(bd or {}).get("uuid"); continue
    secs[page].append((h,bd))
pg="81f817f4de4c638f"
lab=collections.defaultdict(set)
for h,bd in secs[pg]:
    if h.get("type")=="ATTR" and isinstance(bd,dict) and bd.get("key")=="NET":
        lab[bd.get("parentId")].add(bd.get("value"))
multi={g:v for g,v in lab.items() if len(v)>1}
print("wires with multiple NET labels:", multi)
# schematic NET records
nets=[bd for h,bd in secs["c593ec6c30c6307e"]]
print("sch NET doc recs", len(nets))
pr="000e899bbf339f4e"
nets_pcb=sorted({bd.get("name") or bd.get("netName") for h,bd in secs[pr] if h.get("type")=="NET"})
print("PCB nets:", len(nets_pcb), "VREF_4" in nets_pcb, [n for n in nets_pcb if n and "VREF" in n])
