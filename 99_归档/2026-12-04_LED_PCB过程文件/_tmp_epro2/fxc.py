s=open("conn2.py",encoding="utf-8-sig").read()
start=s.index("def touch(a,b,TOL=2.0):")
end=s.index("def ptseg(px,py,a):")
new='''def touch(a,b,TOL=2.0):
    if a["net"]!=b["net"]: return False
    if a["k"]!="V" and b["k"]!="V" and a["lay"]!=b["lay"]: return False
    ka,kb=a["k"],b["k"]
    if ka=="T" and kb=="T": d=segseg(a,b)
    elif ka=="T" and kb in ("V","P"): d=ptseg(b["x"],b["y"],a)
    elif kb=="T" and ka in ("V","P"): d=ptseg(a["x"],a["y"],b)
    else: d=math.hypot(a["x"]-b["x"],a["y"]-b["y"])
    return d <= a["r"]+b["r"]+TOL
'''
s=s[:start]+new+s[end:]
open("conn2.py","w",encoding="utf-8").write(s)
