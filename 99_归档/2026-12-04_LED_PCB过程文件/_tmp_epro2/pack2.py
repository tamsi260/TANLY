import zipfile,os,sys,json
sys.stdout.reconfigure(encoding="utf-8")
DP=os.path.join("..","03_\u786c\u4ef6\u8d44\u6599","03_\u5149\u6e90\u4e0ePCB\u8bbe\u8ba1")
src=os.path.join(DP,"ProPrj_LED\u9a71\u52a8\u677f_2026-12-04.epro2")
dst=os.path.join(DP,"ProPrj_LED\u9a71\u52a8\u677f_2026-12-04_\u5df2\u4fee\u6539.epro2")
epru=open("LED\u9a71\u52a8\u677f_fixed.epru",encoding="utf-8").read()
zin=zipfile.ZipFile(src)
zout=zipfile.ZipFile(dst,"w",zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    data=zin.read(it.filename)
    if it.filename.lower().endswith(".epru"):
        data=epru.encode("utf-8")
    zout.writestr(it,data)
zin.close(); zout.close()
print("repacked",dst,os.path.getsize(dst),"bytes")
z=zipfile.ZipFile(dst); print([ (i.filename,i.file_size) for i in z.infolist()])
print("records",sum(1 for l in epru.split("\n") if l.strip()))
