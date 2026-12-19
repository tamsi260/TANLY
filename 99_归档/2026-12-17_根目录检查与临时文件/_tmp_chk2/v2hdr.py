import json,sys,collections
sys.stdout.reconfigure(encoding="utf-8")
src=open("v2lightdiff.py",encoding="utf-8-sig").read().split("oldp=")[0]
exec(src)
D=load("LED驱动板-3_.epru")
m=netmap(D,False)
# 1) J_MCU_L vs BluePill Header1, J_MCU_R vs Header2
H1=["VBAT","PC13","PC14","PC15","PA0","PA1","PA2","PA3","PA4","PA5","PA6","PA7","PB0","PB1","PB10","PB11","NRST","3V3","GND","GND"]
H2=["3V3","GND","5V","PB9","PB8","PB7","PB6","PB5","PB4","PB3","PA15","PA12","PA11","PA10","PA9","PA8","PB15","PB14","PB13","PB12"]
for hdr,exp in (("J_MCU_L",H1),("J_MCU_R",H2)):
    print("==",hdr)
    for i in range(1,21):
        n=m.get(f"{hdr}.{i}","")
        print(f"  pin{i:2d} 模块脚={exp[i-1]:5s} 板网={n or '(NC)'}")
