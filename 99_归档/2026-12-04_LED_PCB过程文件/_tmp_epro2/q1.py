import json,sys,math
sys.stdout.reconfigure(encoding="utf-8")
D=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
print("LINE sample:",json.dumps(D["lines"][0],ensure_ascii=False))
print("PAD sample:",json.dumps(D["comps"][0]["pins"][0],ensure_ascii=False))
print("string recs:")
raw=open("LED驱动板_fixed.epru",encoding="utf-8-sig").read().split("\n")
for l in raw:
    if '"type":"STRING"' in l: print(l[:400]); break
for l in raw:
    if '"type":"COMPONENT"' in l and '"angle":90' in l: print("J1REC:",l[:300]); break
