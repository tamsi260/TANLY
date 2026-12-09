import json,sys
sys.stdout.reconfigure(encoding="utf-8")
d=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
print(list(d.keys()))
for k,v in d.items():
    print(k, type(v), len(v) if hasattr(v,"__len__") else v)
