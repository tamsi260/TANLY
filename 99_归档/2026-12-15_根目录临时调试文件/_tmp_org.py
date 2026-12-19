import os,hashlib,sys
sys.stdout.reconfigure(encoding="utf-8")
root=r"E:\比赛\挑战杯"
print("--- root files ---")
for f in sorted(os.listdir(root)):
    p=os.path.join(root,f)
    if os.path.isfile(p): print(f, os.path.getsize(p))
print("--- files newer than 12-15 00:00 in workspace (excl 99_归档) ---")
import datetime
for dp,dn,fn in os.walk(root):
    if "99_归档" in dp: continue
    for f in fn:
        p=os.path.join(dp,f)
        try: mt=os.path.getmtime(p)
        except OSError: continue
        t=datetime.datetime.fromtimestamp(mt)
        if t>=datetime.datetime(2026,12,15,0,0):
            print(t.strftime("%m-%d %H:%M"), os.path.relpath(p,root), os.path.getsize(p))
print("--- V31 in step/scripts? ---")
for sub in ["06_脚本与工具","08_实验日志","01_技术方案_V3"]:
    for dp,dn,fn in os.walk(os.path.join(root,sub)):
        for f in fn:
            if any(k in f.upper() for k in ["V31","V3_1","V3.1","STL","STEP"]):
                print(os.path.relpath(os.path.join(dp,f),root))
print("--- assembly step content check ---")
p=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL\00_Full_Assembly_6x50.step"
txt=open(p,encoding="utf-8",errors="ignore").read()
import re
names=re.findall(r"PRODUCT\('([^']+)'",txt)
print(len(txt), sorted(set(names))[:40])
