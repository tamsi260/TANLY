import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump.json",encoding="utf-8-sig"))
for c in D["comps"]:
    if c["des"].startswith("J"):
        print(c["des"],c["x"],c["y"],c["rot"],c["fp"])
        for p in c["pins"]:
            print("  pin",p["num"],p.get("net"),"x",p["x"],"y",p["y"],"rot",p["rot"],"shape",p["shape"])
