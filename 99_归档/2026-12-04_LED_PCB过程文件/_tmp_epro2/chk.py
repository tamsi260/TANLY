import os,sys,json,glob
sys.stdout.reconfigure(encoding="utf-8")
print([f for f in os.listdir(".") if "fixed" in f])
for f in glob.glob("*fixed*"): print(repr(f),os.path.getsize(f))
try:
    d=json.load(open("full_dump_fixed.json",encoding="utf-8-sig"))
    print("keys",list(d.keys()),"lines",len(d["tracks"]),"comps",len(d["comps"]))
except Exception as e: print("ERR",e)
