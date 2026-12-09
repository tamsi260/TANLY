import json,sys
sys.stdout.reconfigure(encoding="utf-8")
P="LED\u9a71\u52a8\u677f_fixed.epru"
# 统计与 J1 焊盘重叠的异网过孔 / 与 LED 焊盘重叠的异网过孔
pads=[]
cents=[(1724.4,"J1_1"),(1803.2,"J1_2"),(1881.9,"J1_3"),(1960.6,"J1_4"),(2039.4,"J1_5"),(2118.1,"J1_6"),(2196.9,"J1_7"),(2275.6,"J1_8")]
bad=[]
for l in open(P,encoding="utf-8-sig"):
    if not l.strip(): continue
    h,b=l.split("||",1); hd=json.loads(h)
    if hd.get("type")!="VIA": continue
    bd=json.loads(b.rstrip("|\r\n ")); x,y=bd["centerX"],bd["centerY"]; r=bd["viaDiameter"]/2
    if 2368-r<=x<=2486+r:
        for cy,nm in cents:
            if abs(y-cy)<=17.7+r:
                net={"J1_1":"V_COM","J1_2":"CH1_N","J1_3":"CH2_N","J1_4":"CH3_N","J1_5":"CH4_N","J1_6":"CH5_N","J1_7":"CH6_N","J1_8":"CH7_N"}[nm]
                if bd["netName"]!=net: bad.append((nm,bd["netName"],x,y))
print("异网压 J1 盘的过孔:",bad)
