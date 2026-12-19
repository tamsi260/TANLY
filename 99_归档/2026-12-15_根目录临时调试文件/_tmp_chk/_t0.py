import json,sys,re
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\LED驱动板-3.epru"
# find the latest epru name
import glob,os
cands=glob.glob(r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\*.epru")+glob.glob(r"E:\比赛\挑战杯\_tmp*")
print("epru files:", [os.path.basename(c) for c in glob.glob(r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\*.epru")])
