import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"x\LED驱动板.epru"
lines=[l for l in open(p,encoding="utf-8-sig").read().split("\n") if l.strip()]
def body(l): return json.loads(l.split("||",1)[1].rstrip("|"))
heads=[]
for i,l in enumerate(lines):
    if l.startswith('{"type":"DOCHEAD"'):
        heads.append((i, body(l)["docType"], body(l)["uuid"]))
for k,(i,t,u) in enumerate(heads):
    if u.startswith("f9f92af3"):
        end=heads[k+1][0] if k+1<len(heads) else len(lines)
        for j in range(i,end):
            b=body(lines[j]); ty=lines[j].split('"type":"')[1].split('"')[0]
            keep={kk:b.get(kk) for kk in ("id","layerId","netName","path","width","centerX","centerY","num","padType","title","text","fontSize") if kk in b}
            if "defaultPad" in b: keep["pad"]=(b["defaultPad"].get("padType"),b["defaultPad"].get("width"),b["defaultPad"].get("height"))
            print(ty, json.dumps(keep,ensure_ascii=False)[:230])
        break
