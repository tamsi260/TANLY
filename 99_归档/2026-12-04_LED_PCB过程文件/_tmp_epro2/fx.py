import re
s=open("drc3.py",encoding="utf-8-sig").read()
s=s.replace('def dseg(px,py,a,b):','def dseg(px,py,b):')
s=s.replace('def dsegrect(a,p):','def dsegrect(a,p):')
open("drc3.py","w",encoding="utf-8").write(s)
