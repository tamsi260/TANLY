import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
for c in D["comps"]:
    if c["des"]=="J1":
        c["x"]+=55
        for p in c["pins"]: p["x"]+=55
        print("J1 back ->",c["x"])
json.dump(D,open("full_dump_fixed.json","w",encoding="utf-8"),ensure_ascii=False)
