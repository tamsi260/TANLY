import sys,json,re
sys.stdout.reconfigure(encoding="utf-8")
s=open("LED驱动板_fixed.epru",encoding="utf-8-sig").read()
print("width118:",s.count('"width":118')," width110:",s.count('"width":110'))
for l in s.split("\n"):
    if '"num":"MH1"' in l:
        i=l.find('"defaultPad"'); print(l[i:i+160])
