import shutil,os,sys
sys.stdout.reconfigure(encoding="utf-8")
DP=os.path.join("..","03_\u786c\u4ef6\u8d44\u6599","03_\u5149\u6e90\u4e0ePCB\u8bbe\u8ba1")
FIG=os.path.join(DP,"PCB\u68c0\u67e5\u9644\u56fe")
for src,dst in (("fix3_top.png","\u6700\u7ec8\u4fee\u6539\u540e_\u9876\u5c42.png"),("fix3_bottom.png","\u6700\u7ec8\u4fee\u6539\u540e_\u5e95\u5c42.png")):
    shutil.copy(src,os.path.join(FIG,dst))
print("copied",os.listdir(FIG))
