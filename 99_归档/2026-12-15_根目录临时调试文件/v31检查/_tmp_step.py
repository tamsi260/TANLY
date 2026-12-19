import sys,re
sys.stdout.reconfigure(encoding="utf-8")
base=r"03_硬件资料\03_光源与PCB设计\03_光机结构定型版_6x50_CNC与工程图\01_三维模型_STEP与STL"
for f in ["05_V31_MicroGrid_EndCap_Phi7p85.step","06_V31_Collar_Spacer_1p5mm.step"]:
    t=open(base+"\\"+f,encoding="utf-8",errors="ignore").read()
    print("==",f,len(t))
    print(" name:",re.findall(r"PRODUCT\('([^']+)'",t)[:3])
    print(" solids:",t.count("MANIFOLD_SOLID_BREP"),"units:",re.findall(r"SI_UNIT\([^)]*\)",t)[:2])
    print(" desc:",re.findall(r"FILE_DESCRIPTION\(\(([^)]*)\)",t)[:1])
