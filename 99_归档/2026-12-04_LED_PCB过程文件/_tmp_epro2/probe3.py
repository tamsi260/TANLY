import json,sys
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump.json",encoding="utf-8-sig"))
for l in D["lines"]:
    if l["id"].startswith("f929ab"): print("f929ab",l)
    if l["id"].startswith("3e4868"): print("3e4868",l)
    if l["id"].startswith("4cf69bf1") or l["id"].startswith("4cf69b"): print("4cf6",l)
for c in D["comps"]:
    if c["des"] in ("D2","D5"):
        print(c["des"],c["x"],c["y"],c["rot"],[(p["num"],p["net"],round(p["x"],2),round(p["y"],2)) for p in c["pins"]])
