import json,sys
sys.stdout.reconfigure(encoding="utf-8")
p="LED驱动板-3.epru"; sec=None; recs=[]
for l in open(p,encoding="utf-8-sig"):
    t=l.strip()
    if not t: continue
    i=t.find("||")
    if i<0: continue
    try: h=json.loads(t[:i])
    except Exception: continue
    b=t[i+2:].rstrip("|")
    try: bd=json.loads(b) if b else None
    except Exception: bd=None
    if h.get("type")=="DOCHEAD": sec=(bd or {}).get("uuid"); continue
    if sec=="000e899bbf339f4e": recs.append((h,bd))
for h,b in recs:
    if h.get("type")=="COMPONENT":
        print("COMP keys:", list(b.keys())[:14]); print(json.dumps(b,ensure_ascii=False)[:600]); break
for h,b in recs:
    if h.get("type")=="PAD": print("PAD:", json.dumps(h), "|", json.dumps(b,ensure_ascii=False)[:300]); break
for h,b in recs:
    if h.get("type")=="PAD_NET": print("PADNET:", json.dumps(h), "|", json.dumps(b,ensure_ascii=False)[:300]); break
for h,b in recs:
    if h.get("type")=="META": print("META:", json.dumps(b,ensure_ascii=False)[:300]); break
