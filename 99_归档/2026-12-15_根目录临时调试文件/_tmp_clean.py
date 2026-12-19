import os,sys,shutil
sys.stdout.reconfigure(encoding="utf-8")
root=r"E:\比赛\挑战杯"
arc=os.path.join(root,r"99_归档\2026-12-15_根目录临时调试文件")
moved=[]
for f in sorted(os.listdir(root)):
    if f.startswith("_tmp_") and f.endswith(".py"):
        shutil.move(os.path.join(root,f),os.path.join(arc,f)); moved.append(f)
print("moved",len(moved))
# read md for refs
p=os.path.join(root,r"03_硬件资料\03_光源与PCB设计\驱动板_已打样返修说明_VREF4.md")
s=open(p,encoding="utf-8").read()
import re
for m in re.finditer(r"driver_zoom[^\s`)]*",s): print("ref:",m.group(0))
print("len",len(s))
# pycache removal
n=0
for dp,dn,fn in os.walk(root):
    if "99_归档" in dp: continue
    if os.path.basename(dp)=="__pycache__":
        shutil.rmtree(dp); n+=1
print("removed pycache",n)
