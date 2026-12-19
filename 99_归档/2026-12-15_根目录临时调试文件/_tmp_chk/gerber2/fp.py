import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("FlyingProbeTesting.json",encoding="utf-8"))
print(list(D.keys()))
print({k:(len(v) if isinstance(v,(list,dict)) else v) for k,v in D.items()})
s=json.dumps(D)[:600]; print(s)
