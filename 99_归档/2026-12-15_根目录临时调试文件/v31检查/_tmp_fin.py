import os,sys,shutil
sys.stdout.reconfigure(encoding="utf-8")
root=r"E:\比赛\挑战杯"
p=os.path.join(root,r"03_硬件资料\03_光源与PCB设计\驱动板_已打样返修说明_VREF4.md")
s=open(p,encoding="utf-8").read()
s=s.replace("driver_zoom_U4_RPD4.png","返修割线_U4_RPD4_Gerber.png").replace("driver_zoom_U5.png","返修割线_U5_Gerber.png")
open(p,"w",encoding="utf-8").write(s)
d=os.path.join(root,r"03_硬件资料\03_光源与PCB设计\驱动板返修附图")
for f in ["driver_zoom_U4_RPD4.png","driver_zoom_U5.png"]:
    fp=os.path.join(d,f)
    if os.path.exists(fp): os.remove(fp)
print("dups removed; folder:",sorted(os.listdir(d)))
arc=os.path.join(root,r"99_归档\2026-12-15_根目录临时调试文件\v31检查")
os.makedirs(arc,exist_ok=True)
n=0
for f in sorted(os.listdir(root)):
    if f.startswith("_tmp_") and f.endswith(".py"):
        shutil.move(os.path.join(root,f),os.path.join(arc,f)); n+=1
print("moved rest",n)
print("root:",sorted(os.listdir(root)))
