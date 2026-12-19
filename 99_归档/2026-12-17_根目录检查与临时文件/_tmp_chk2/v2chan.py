import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
src=open("v2lightdiff.py",encoding="utf-8-sig").read().split("oldp=")[0]
exec(src)
D=load("LED驱动板-3_.epru")
m=netmap(D,False)
for k,v in sorted(m.items()):
    if k.startswith(("CFB1.","CFB7.","RG1.","RG7.","RFB1.","RS1.","Q1.","Q7.","CFB4.","RG4.","RFB4.","RS4.","Q4.","U5.","U6.","U4.")):
        print(k,"=",v)
