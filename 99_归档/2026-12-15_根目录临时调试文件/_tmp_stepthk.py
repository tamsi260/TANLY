import sys,os,re
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
for f in ["05_V31_MicroGrid_EndCap_Phi7p85.step","06_V31_Collar_Spacer_1p5mm.step"]:
    t=open(os.path.join(base,f),encoding="utf-8",errors="ignore").read()
    print("="*20,f,"len",len(t))
    for line in t.splitlines():
        if any(k in line for k in ("PRODUCT(","MANIFOLD_SOLID_BREP","CARTESIAN_POINT","file_name","FILE_NAME","FILE_DESCRIPTION")):
            print(line[:160])
    print("--- shapes:",re.findall(r"MANIFOLD_SOLID_BREP\('([^']*)'",t))
    print("--- product:",re.findall(r"PRODUCT\('([^']*)','([^']*)'",t)[:5])
