import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED驱动板-3.epru"
for l in open(P,encoding="utf-8-sig"):
    t=l.strip()
    if not t or not t.startswith('{"type":"DOCHEAD"'): continue
    i=t.find("||"); b=t[i+2:].rstrip("|")
    try: bd=json.loads(b)
    except Exception: continue
    print(bd.get("docType"), bd.get("uuid"), bd.get("title") or bd.get("name"))
