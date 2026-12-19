import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("FlyingProbeTesting.json",encoding="utf-8"))
print(D["pins"]["fields"]); 
for r in D["pins"]["rows"]:
    if r[0] in ("U4",) or (isinstance(r[0],int)==False): pass
print(D["pins"]["rows"][:4])
print(len(D["components"]["rows"]),len(D["pins"]["rows"]))
rows=[r for r in D["pins"]["rows"]]
for r in rows:
    s=str(r)
    if ("U4" in s) or ("U5" in s) or ("RPD4" in s): print(r)
