import sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\Documents\LCEDA-Pro\projects\LED驱动板-3\pcb\PCB2.epcb2"
raw=open(p,encoding="utf-8",errors="ignore").read()
print(len(raw)); print(raw[:400])
import re
for pat in ("2857.2","2864.4","2778.7","2872.8","2865.6","7278624"):
    print(pat, raw.count(pat))
