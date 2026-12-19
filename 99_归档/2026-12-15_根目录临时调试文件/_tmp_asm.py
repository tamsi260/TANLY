import re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL\00_Full_Assembly_6x50.step"
t=open(p,encoding="utf-8",errors="ignore").read()
for k in ["MANIFOLD_SOLID_BREP","PRODUCT(","NEXT_ASSEMBLY_USAGE_OCCURRENCE","FILE_NAME","FILE_DESCRIPTION"]:
    print(k, t.count(k))
print(sorted(set(re.findall(r"PRODUCT\('([^']{1,60})'",t))))
print("--- 99_归档 top ---")
import os
for n in sorted(os.listdir(r"99_归档")): print(n)
print("--- 99_归档 sub of 2026-12-15 ---")
for n in sorted(os.listdir(r"99_归档\2026-12-15_根目录临时调试文件")): print(n)
print("--- 99_归档 子目录 ---")
for dp,dn,fn in os.walk(r"99_归档\2026-12-15_根目录临时调试文件"):
    if dp.count(os.sep)>3 or "pip-" in dp: continue
    print(os.path.relpath(dp, r"99_归档"), len(fn))
