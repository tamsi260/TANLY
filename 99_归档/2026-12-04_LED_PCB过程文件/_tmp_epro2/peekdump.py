import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump.json",encoding="utf-8-sig"))
print(list(D.keys()))
for k,v in D.items():
    print(k, type(v), (len(v) if hasattr(v,"__len__") else v))
print(json.dumps(D.get("outline"),ensure_ascii=False)[:300])
for k in D:
    if isinstance(D[k],list) and D[k]:
        print("SAMPLE",k,json.dumps(D[k][:2],ensure_ascii=False)[:400]); break
