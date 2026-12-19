import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
page=None
comp=collections.defaultdict(dict)   # comp -> num -> net
pads={}
for l in open(P,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:]
    while b and b[-1]=="|": b=b[:-1]
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD":
        page=(bd or {}).get("uuid"); continue
    if page!="4c85113f2f6b52e8": continue
    if h.get("type")=="PAD_NET":
        hd=h.get("id","")
        try: keys=json.loads(hd)
        except Exception: keys=[]
        # ["PAD_NET", uuid, padNum, padId]
        padnum=keys[2] if len(keys)>2 else "?"
        pads.setdefault(str(keys[1]),{})[padnum]=(bd or {}).get("padNet")
        continue
    if h.get("type")=="PAD":
        print("PAD rec fields:", list(bd.keys())[:8]); break
print("padnet sample count:",len(pads))
