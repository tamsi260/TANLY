import os,sys,re
sys.stdout.reconfigure(encoding="utf-8")
root=r"E:\比赛\挑战杯"
md=open(os.path.join(root,r"03_硬件资料\03_光源与PCB设计\驱动板_已打样返修说明_VREF4.md"),encoding="utf-8").read()
print("--- image refs in 返修说明 ---")
for m in re.findall(r"[^\n]*\.(?:png|jpg)[^\n]*",md): print(m.strip()[:160])
print("--- 01_设计方案与配图 ---")
d=os.path.join(root,r"03_硬件资料\03_光源与PCB设计\01_设计方案与配图")
for f in sorted(os.listdir(d)): print(f, os.path.getsize(os.path.join(d,f)))
print("--- 02_EDA工程与导出 ---")
d=os.path.join(root,r"03_硬件资料\03_光源与PCB设计\02_EDA工程与导出")
for f in sorted(os.listdir(d)): print(f, os.path.getsize(os.path.join(d,f)))
print("--- 03_光源与PCB设计 root ---")
d=os.path.join(root,r"03_硬件资料\03_光源与PCB设计")
for f in sorted(os.listdir(d)): print(f, os.path.isdir(os.path.join(d,f)))
print("--- pycache dirs ---")
for dp,dn,fn in os.walk(root):
    if "99_归档" in dp: continue
    if "__pycache__" in dp: print(os.path.relpath(dp,root), len(fn))
