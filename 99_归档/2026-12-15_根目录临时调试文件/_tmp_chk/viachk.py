import re,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\_tmp_chk\gerber2\Drill_PTH_Through_Via.DRL"
hits=[]
for l in open(p,encoding="utf-8",errors="ignore"):
    m=re.match(r"X(-?[\d.]+)Y(-?[\d.]+)",l.strip())
    if m: hits.append((float(m.group(1)),float(m.group(2))))
for t in [(66.421,54.61),(66.421,73.533)]:
    best=min(hits,key=lambda h:(h[0]-t[0])**2+(h[1]-t[1])**2)
    print(t,"nearest via",best,"dist %.3f mm"%(((best[0]-t[0])**2+(best[1]-t[1])**2)**0.5))
print("total vias",len(hits))
