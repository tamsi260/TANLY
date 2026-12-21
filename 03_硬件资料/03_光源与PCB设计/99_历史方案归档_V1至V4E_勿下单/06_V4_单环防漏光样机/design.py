"""V4A prototype. Coordinates in mm, looking at the LED side. Run from the project tree."""
from pathlib import Path
from math import sin,cos,radians,hypot
import csv,re
out=Path(__file__).resolve().parent
base=out.parents[2]
source=next(out.parent.glob("03_*6x50*/01_*"),out/'CAD_inputs')
def xy(r,t):
    return (r*cos(radians(t)),r*sin(radians(t)))
# theta = radial direction. Order follows wavelengths, not the channel order of the old board.
parts=[
('RYL','Royal Blue','50 / 450–455 峰值',20,10),
('BLU','Blue','20 / 465–470 主波长',20,130),
('CYN','Cyan','20 / 496–500 主波长',30,50),
('GRN','Green','20 / 525–530 主波长',30,170),
('550','Green 550','540–560 峰值，选 550 附近',35,90),
('AMB','Amber','10 / 585–590 主波长',20,30),
('RED','Red','40 / 624–634 主波长',20,150)]
holes=[xy(21.7,t) for t in range(45,360,90)]
wires=[(21.7,6.3-1.8*i) for i in range(8)]
leds=[]
for ch,(key,name,band,width,theta) in enumerate(parts,1):
    pn='SMB1N-550H' if ch==5 else 'L1C1-'+key+'1000000000'
    for j in range(2):
        t=theta+180*j
        x,y=xy(9.2,t)
        leds.append((f'D{(ch-1)*2+1+j}',ch,pn,t,x,y,'V_COM' if j==0 else f'CH{ch}_MID',f'CH{ch}_MID' if j==0 else f'CH{ch}_N'))
def poly(x,y,t,w,h):
    a,b=xy(1,t)
    return [(x+a*i-b*j,y+b*i+a*j) for i,j in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
def envelope(c):
    _,ch,_,t,x,y,*_=c
    return poly(x,y,t,6,6) if ch==5 else poly(x,y,t,2.4,2.4)
def table(filename,headers,rows):
    with (out/filename).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(headers);w.writerows(rows)
if __name__=='__main__':
    from shapely.geometry import Polygon
    polys=[Polygon(envelope(c)) for c in leds]
    sep=min((p.distance(q),leds[i][0],leds[j][0]) for i,p in enumerate(polys) for j,q in enumerate(polys[:i]))
    margin=min(13.5-hypot(x,y) for c in leds for x,y in envelope(c))
    print(sep,margin)
    assert sep[0]>.35 and margin>.7
    table('LED布局参考_非贴片机文件.csv',['位号','通道','料号','径向角度_deg_非封装旋转','X_mm_灯面向右','Y_mm_灯面向上','阳极网络','阴极网络'],
          [[d,ch,p,t,round(x,4),round(y,4),a,k] for d,ch,p,t,x,y,a,k in leds])
    table('选型与询价.csv',['通道','厂牌','订货料号','分档目标_nm_需确认供货','典型FWHM_nm','装机数量','数据手册'],
          [[i,'Roithner' if i==5 else 'Lumileds',leds[i*2-2][2],p[2],p[3],2,'https://www.roithner-laser.com/datasheets/led_highsingle/smb1n-550h.pdf' if i==5 else 'https://lumileds.com/wp-content/uploads/files/DS144-luxeon-c-color-line-datasheet.pdf'] for i,p in enumerate(parts,1)])
    table('线束转接.csv',['沿用光源板J1脚号','网络','焊盘X_mm','焊盘Y_mm','焊盘宽X','焊盘高Y'],[[i,'V_COM' if i==1 else f'CH{i-1}_N',x,round(y,2),2,1.1] for i,(x,y) in enumerate(wires,1)])
    # ASCII DXF, mm. Separate reference layers from the actual outline.
    a=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']
    def ent(kind,layer,*pairs):
        a.extend(['0',kind,'8',layer]);a.extend(str(q) for q in pairs)
    def edges(layer,p):
        for (x,y),(u,v) in zip(p,p[1:]+p[:1]):ent('LINE',layer,10,x,20,y,11,u,21,v)
    for x,y in holes:ent('CIRCLE','NPTH',10,x,20,y,40,1.4)
    for r,la in [(24,'OUTLINE'),(13.5,'REF_APERTURE'),(18.65,'REF_SEAT'),(9.2,'REF_LED')]:ent('CIRCLE',la,10,0,20,0,40,r)
    for c in leds:
        edges('REF_COURTYARD',envelope(c));ent('TEXT','REF_LABELS',10,c[4]-.7,20,c[5]-.3,40,.65,1,c[0])
    for x,y in wires:edges('REF_WIRES',poly(x,y,0,2,1.1))
    (out/'PCB_48mm_机械边界与布局参考.dxf').write_text('\n'.join(a+['0','ENDSEC','0','EOF','']),encoding='ascii')
    cfg=next(base.glob('09_*/STM32*/Core/Inc/app_config.h')).read_text(encoding='utf8')
    cfg=cfg[:cfg.index(' * 1.000A')]+''' * V4A sample: 62 counts = 99.90 mA nominal. Software cap only. */
#define LED_CHANNELS        7U
#define LED_MAX_MA          100U
#define DAC_VREF_MV         3300U
#define DAC_CODE_MAX        62U
#define DAC_CODE_ZERO       0U
#define LED_AVG_MA_MAX      60U

'''+cfg[cfg.index('/* ---------------- MCP4725'):]
    (out/'app_config_V4A_sample.h').write_text(cfg,encoding='utf8')
    for ma in range(1001):
        assert min(62,(min(ma,100)*2048+1650)//3300)*3300/2048<=100
    print('DAC code 62:',62*3300/2048,'mA; output',out)
