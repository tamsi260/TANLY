import os,hashlib,sys
sys.stdout.reconfigure(encoding="utf-8")
root=r"E:\比赛\挑战杯"
def md5(p): return hashlib.md5(open(p,"rb").read()).hexdigest()
d=r"03_硬件资料\03_光源与PCB设计\驱动板返修附图"
print("--- 返修附图 hashes ---")
h={}
for f in sorted(os.listdir(d)):
    p=os.path.join(d,f); h.setdefault(md5(p),[]).append(f)
for k,v in h.items():
    print(k[:8], v)
print("--- 光机结构定型版 tree ---")
b=os.path.join(root,r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图")
for dp,dn,fn in os.walk(b):
    for f in sorted(fn):
        p=os.path.join(dp,f)
        print(os.path.relpath(p,b), os.path.getsize(p))
print("--- 08_实验日志 ---")
for f in sorted(os.listdir(os.path.join(root,"08_实验日志"))): print(f, os.path.getsize(os.path.join(root,"08_实验日志",f)))
print("--- .gitignore ---")
print(open(os.path.join(root,".gitignore"),encoding="utf-8").read())
print("--- 06_脚本与工具 ---")
for dp,dn,fn in os.walk(os.path.join(root,"06_脚本与工具")):
    if "__pycache__" in dp: continue
    for f in sorted(fn): print(os.path.relpath(os.path.join(dp,f),root))
