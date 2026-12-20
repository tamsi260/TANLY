from layout import *
import numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as ft
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as C
for k,n in [('R','Deng'),('B','Dengb')]:ft.registerFont(TTFont(k,'C:/Windows/Fonts/'+n+'.ttf'))
filename=out/'V4E_3535单面铝基板设计评审.pdf'
p=Canvas(str(filename),pagesize=(1100,780))
p.setTitle('V4E | 七通道光源与遮光装配台 • 设计评审')
ink='#142f40';teal='#006d6c';slate='#496477';soft='#edf4f5';warn='#ac4717';orange='#eb8548';blue='#29718f'
def txt(x,y,v,size=15,c=ink,b=False,align='left',limit=None):
    f='B' if b else 'R';w=ft.stringWidth(v,f,size)
    if limit and w>limit:size*=limit/w;w=limit
    assert x+w<=1095 or align!='left',(x,y,v,w)
    p.setFont(f,size);p.setFillColor(C(c));getattr(p,{'left':'drawString','mid':'drawCentredString','right':'drawRightString'}[align])(x,780-y,v)
def rect(x,y,w,h,c):
    p.setFillColor(C(c));p.rect(x,780-y-h,w,h,fill=1,stroke=0)
def line(x,y,u,v,c=slate,w=1):
    p.setStrokeColor(C(c));p.setLineWidth(w);p.line(x,780-y,u,780-v)
def polygon(vertices,color,edge=ink):
    q=p.beginPath()
    for i,(x,y) in enumerate(vertices):(q.lineTo if i else q.moveTo)(x,780-y)
    q.close();p.setLineWidth(.65);p.setStrokeColor(C(edge));p.setFillColor(C(color));p.drawPath(q,fill=1)
def circle(x,y,r,col,fill=None):
    p.setLineWidth(.85);p.setStrokeColor(C(col));p.setFillColor(C(fill or col));p.circle(x,780-y,r,fill=int(bool(fill)),stroke=1)
def header(i,title,sub):
    rect(0,0,1100,7,teal)
    txt(44,38,'TANLY    /    OPTOMECHANICS      +      V4E     •     2026.12.20',13,teal,True)
    txt(1055,38,'样机评审稿     /     单位 mm     /     不按图量取尺寸',13,slate,False,'right')
    txt(44,83,title,30,ink,True);txt(44,116,sub,16,slate)
    line(44,137,1056,137,'#b8ccce')
    line(44,735,1056,735,'#b8ccce')
    txt(44,758,'保留 Board2 恒流驱动、同轴镜筒与 6 × 50 六角棒     /     需完成首件试装、温升和实拍验证',12,slate)
    txt(1055,758,'V4E      /      0'+str(i)+'    —    06',13,teal,True,'right')
def block(x,y,h,body,w=455):
    txt(x,y,h,18,teal,True)
    for j,l in enumerate(body):txt(x,y+27+j*22,l,15,ink,False,limit=w)
def note(y,v):
    rect(44,y,1012,47,soft);txt(61,y+29,v,16,teal,True,limit=974)
def table(x,y,widths,rows,h=37):
    for i,row in enumerate(rows):
        rect(x,y+i*h,sum(widths),h,ink if i==0 else (soft if i%2 else '#fafbfb'))
        u=x
        for j,l in enumerate(row):
            txt(u+10,y+i*h+h*.65,l,14,'#ffffff' if i==0 else ink,j==0 or not i,limit=widths[j]-18);u+=widths[j]
palette=['#4650b0','#1276ca','#00949a','#2d8c4f','#819510','#ce7910','#bc393c']
def col(n):
 if n==V:return '#6f2b7c'
 if n.startswith(('TH','MP')):return '#b2b9bf'
 return palette[int(n[2])-1]
import math
def board(X,Y,k,highlight=0):
 def xy2(x,y):return X+x*k,Y-y*k
 t=math.degrees(math.acos(-26/28))
 polygon([xy2(*xy(28,u)) for u in np.linspace(-t,-math.degrees(math.asin(11/28)),220)]+[xy2(35,-11),xy2(35,11)]+[xy2(*xy(28,u)) for u in np.linspace(math.degrees(math.asin(11/28)),t,220)],'#f8f9f5')
 for x,y in holes:circle(*xy2(x,y),1.4*k,slate,'#d3dce3')
 for n,w,pts in tracks:
  cc=col(n) if not highlight or n in (V,N(highlight),M(highlight)) else '#dadfe2'
  p.setLineCap(1)
  for pt,qt in zip(pts,pts[1:]):line(*xy2(*pt),*xy2(*qt),cc,w*k)
 for d,j,n,pts in pads:
  cc=col(n)
  if highlight and n not in (V,N(highlight),M(highlight)):cc='#d0d7de'
  polygon([xy2(*pt) for pt in pts],cc,cc)
 for d,ch,b,t,x,y,a,k1 in leds:
  u,v=xy2(*xy(9.0,t));circle(u,v,9,'#ffffff','#ffffff');txt(u,v+4,str(ch),12,palette[ch-1],True,'mid')
  u,v=xy2(*xy(18.75,t));txt(u,v+3,'−',10,ink,True,'mid')
 for j,(x,y) in enumerate(wires):
  u,v=xy2(x-2.55,y)
  txt(u,v+3,'+' if j==0 else str(channel(sorder[j])),9,ink,True,'mid')
header(1,'14 颗同款 3535，七路各两串，单面铝基板','下图按实际焊盘与铜线坐标绘制。灯面朝上，平边在左，线束在右。彩色表示不同通道，实物建议采用高反射白色阻焊。')
board(276,407,8.75)
block(610,181,'01    只有灯面一层铜',['Φ56 + 22 宽板舌，左侧削平，厚 1.0，铜厚目标 35 μm。','4 × Φ2.8 非金属化孔，节圆 Φ51.2，起角 45°。','背面铝芯不导电接线，不使用过孔、飞线或零欧跨接。'],442)
block(610,305,'02    相同颜色对置 180°',['灯心半径 16.2，间隔 25.714°。内侧数字为通道。','紫色为共阳。灰色散热岛逐颗浮置。奇数位号的负极','沿灯间通道接至对侧偶数位号正极，外圈为独立回线。'],442)
block(610,429,'03    导出后的单铜层检查',['15 个电气网、14 个散热岛、2 个固定岛，共 31 块。','VCOM 最窄 0.420，其余最窄 0.220，异网间距最小 0.215。','铜到板边至少 0.775，铜到机械孔至少 0.822。','板厂若要求更大间距，须先改线复核。'],442)
for j,c in enumerate(palette):
 rect(610+62*j,560,42,5,c);txt(610+62*j,585,'CH'+str(j+1),13,c,True)
txt(610,626,'源文件可编辑，CAM 仅供工艺评审。',15,warn,True)
note(675,'保留原 J1 线序。灯面朝上、平边在左、出线口在右，从下到上为共阳、CH1 至 CH7。恢复 PH2.0 卧贴插座。')
p.showPage()
header(2,'按已有色焦移曲线选七档灯珠','商品编号 1099795270382，波长和电压取自用户提供的商家截图。估算以每档中值作为波长，实际焦位以实测光谱和标定为准。')
data=np.array([[450,-130],[459,-114.5],[479,-86],[500,-57.5],[524,-29],[551,-1],[583,27.5],[624,56],[650,69]])
z=[np.interp(np.mean([float(u) for u in b.split('-')]),data[:,0],data[:,1]) for b,*_ in bands]
rows=[['通道','灯珠位号','商家选项 / nm','两串电压 / V','估算焦移 / μm','层间距 / μm','建议买 / 装']]
for j,(b,c,u,v) in enumerate(bands):
 rows.append([f'CH{j+1}',f'D{2*j+1}、D{2*j+2}',c+'  '+b,f'{2*u:.1f}–{2*v:.1f}',f'{z[j]:+.1f}',f'{z[j]-z[j-1]:.1f}' if j else '—','4 / 2'])
table(44,162,[90,129,188,142,157,157,149],rows,37)
line(85,512,1010,512,'#c6d4d4',3)
for j,u in enumerate(z):
 x=85+925*(u-z[0])/(z[-1]-z[0]);circle(x,512,6,palette[j],palette[j]);txt(x,496,f'{u:.1f}',14,ink,True,'mid')
txt(46,553,f'预计覆盖 {z[-1]-z[0]:.1f} μm，六段间距约 {min(np.diff(z)):.1f}–{max(np.diff(z)):.1f} μm。仅用于比较档位，不能替代成像标定。',16,teal,True)
txt(46,590,'商家表中各档上限均为 ≤700 mA，没有给出光谱半高宽。优先测 CH5 黄绿色与 CH6 金丝黄是否出现宽谱、蓝泵峰或双峰。',15,ink)
txt(46,620,'选无星形小板的裸灯珠。推荐同批各买 4 颗，选出亮度、光谱接近的两颗对装。先小电流逐路测光，避免过曝。',15,ink)
txt(46,649,'点击打开淘宝原商品',13,teal,True);p.linkURL('https://item.taobao.com/item.htm?id=1099795270382',(45,124,241,150))
note(675,'不要沿用 1 A 峰值设置。建议假负载核验后从 20 mA 开始。使用原 12 V 线性驱动时，还要实测低正向电压通道的驱动管温升。')
p.showPage()
header(3,'J1 原插座   /   WAFER-PH2.0-8PWT-W1-P','下图单独突出 CH5。每个封装的外侧为 1 脚 K，内侧为 2 脚 A。外侧短线表示负极，极性按商家尺寸图的二极管符号解释。')
board(242,411,8.38,5)
rows=[['板端下至上','网络','旧 J1 针号','Y / mm']]
for j,(x,y) in enumerate(wires):
 ch=channel(sorder[j]) if j!=0 else 0
 rows.append([str(j+1),N(ch) if ch else V,str(ch+1),f'{y:+.1f}'])
table(561,159,[120,146,120,107],rows,31)
block(561,477,'焊盘按商家图重建，需实物确认',['灯体 3.45 × 3.45，高 2.00。中心散热岛总长 4.60，','主体长 3.70、宽 1.10。电极长 3.40，含凸头总跨 3.65。','图中未完全标注的电极边界按距中心 0.925 至 1.65','建模。开窗单边外扩 0.04。散热岛与电极不得桥连。','先用样品核实标记、底部尺寸和热焊盘电气属性。'],486)
note(675,'推荐先做 1:1 试放，再交板厂确认铝基板加工能力。未生成钢网层，未进行贴片回流验证，位号表角度不可直接作为机贴角度。')
p.showPage()
header(4,'积分腔和装配台随板框扩大','保留原镜筒接口和 6 × 50 石英棒。平边朝向相邻主镜筒，线槽朝外。须用新版 24 mm 宽槽主座。全部机械件与 V4D 通用。')
p.drawImage(str(out/'V4E_装配与剖切.png'),38,203,width=548,height=418)
block(594,181,'防漏光结构',['白色 PTFE 外径 45.90，灯侧内径 38.00。','入口单边厚 3.95，片槽处 3.25。连续铝壁隔光，','出线槽内侧保留 1.00 金属。上座外径 58.4，','靠主镜筒侧削平至 X = −27.5。'],460)
block(594,328,'可拆薄片',['扩散片 Φ39.10 × 0.20，先空槽测试。','灯体连焊料按高 2.15 包络，距膜余 0.90。','棒顶 Z = 33.20，喉口 Z = 33.55，间隙 0.35。','复核压紧量、定位误差、端面平行度与温升。'],460)
block(594,478,'亮度与实际光谱需另测',['假设腔壁反射率 95%、板面 78%，无片点源模型','估算直接过孔 0.87%，总到孔 7.13%。若板面反射率','提高到 92%，总到孔约 12.42%。未含镜筒及真实','透镜配光。先验证最暗通道和可接受的曝光时间。'],460)
txt(45,625,'STEP 回读 23 个实体，253 对名义几何无重叠。未模拟线束、紧固件、焊料实际形状、镜筒周边器件和热变形。',15,slate)
note(675,'遮光层阻止外逸，不能保证回收透过 PTFE 的光。先验证裸棒、空槽白场和芯片高光，再决定是否加入扩散片。')
p.showPage()
header(5,'匀光片装配   /   05 薄膜由 01 杯体和 04 压环限位','本图为入口边缘放大剖面，轴向与径向比例不同。先试空槽，再试 10°，最后按需试 20°。')
rect(50,185,462,26,ink);txt(70,204,'06    铝基灯板，发光面向下',15,'#ffffff',True)
rect(98,211,144,96,orange);txt(115,247,'3535 LED',16,ink,True);txt(115,273,'高度预留 2.15',14)
rect(349,211,163,133,'#add9cc');txt(365,256,'04    压环',17,ink,True);txt(365,287,'厚 3.00',15)
rect(49,351,343,10,'#cd5819')
rect(405,344,107,17,'#8ec0ad');rect(349,361,163,110,'#8ec0ad')
txt(364,401,'01    杯体',17,ink,True);txt(364,429,'槽深 0.25',15)
line(272,307,272,351);line(266,307,278,307);line(266,351,278,351)
txt(282,333,'0.90',14,warn,True)
txt(53,388,'05    膜厚 0.20，边缘落在台阶上',15,warn,True)
txt(53,416,'通光孔 Φ38，膜 Φ39.10，槽 Φ39.40',14)
txt(53,447,'下方通往锥腔和石英棒',14,slate)
block(550,182,'采购规格',['圆对称微结构扩散膜，450–650 nm，优先全角 FWHM 10°。','备选 20°，目标单次透过率 ≥90%，无背胶，成品厚 0.20。','先确认供应商厚度含基材及微结构，不计可剥保护膜。'],500)
block(550,303,'装配顺序',['杯口朝上，吹净台阶。取下运输保护膜，用镊子夹边落片。','放入压环，确认不夹边、不鼓起。再装灯板、热垫和上盖。','交叉均匀锁紧。固定后检查膜与灯珠无接触。'],500)
block(550,425,'轴向靠限位，避免强压',['压环落在杯体硬台阶上。厚 0.20 的膜在槽内有 0.05 游隙。','如有异响，先量槽深和膜厚，再选薄环垫，只放在外围。','光孔内禁用胶。松紧由尺寸控制，加大拧紧力不能消除游隙。'],500)
txt(50,574,'方向试验',17,teal,True)
txt(50,602,'以 Luminit LSD 为例，微结构朝 LED 通常更利于透光，朝石英棒更利于隐藏灯珠。其他型号按供应商说明安装。',15)
txt(50,633,'点击查看厂商说明',14,teal,True);p.linkURL('https://luminitco.com/resources/faqs-for-light-shaping-diffusers/',(49,137,230,164))
note(675,'改用其他膜厚时重算槽深、片边搭接及灯珠净空。旋转或搬动灯头时，膜片应始终留在台阶内且无明显翘曲。')
p.showPage()
header(6,'供电压降与旧图曝光的条件估算','电阻按 35 μm 铜、室温中心线估算。每次仅开一路，不含线束、连接器、焊盘接触、串联中线及回线。')
table(44,157,[183,152,160,161,162,194],[['版本','入口主干','穿环段','中心支线','单路 VCOM','300 mA 压降'],['V4D','0.34','0.22','0.50','0.325 Ω','97.5 mV'],['V4E','0.60','0.42','0.80','0.178 Ω','53.5 mV']],32)
txt(45,286,'基于 10数据 / 实拍 / 002，假设各路发射总功率和探测响应与旧样机相同，以中位灰度约半满量程作比较。',15,slate)
table(44,308,[105,155,189,220,343],[['通道','旧曝光 / ms','旧图中位灰度','折算曝光 / ms','限制与建议']]+[[str(i+1),a,b,c,d] for i,(a,b,c,d) in enumerate([
('2.099','47344','8.0','先验最暗组，查最高可用帧率'),('2.278','46768','8.8','优先验证，旧数据中曝光最长'),('2.189','47760','8.3','与前两路同步测'),('无','无','未知','先查驱动选通，再补测'),('0.161','44352','0.75','旧片重度饱和，换灯后不可照搬'),('0.195','48144','0.84','旧片重度饱和，换灯后不可照搬'),('0.656','50128','2.36','旧四颗改两颗，总功率可能变化')])],31)
txt(45,588,'折算值 = 旧曝光 × 32760 / 旧中位灰度 × 旧腔到孔比 / (0.07125 × 0.90)。旧内环取 0.40408，外环取 0.35312。',14)
txt(45,620,'0.90 是一次透过的假设。未模拟反复穿膜、配光变化、实际光谱或相机接收角。新灯总功率若仅旧灯一半，折算时间翻倍。',14)
note(675,'上述数值用于选择试拍曝光档，不能承诺亮度或帧率。最终依据固定增益下同一白板和芯片的曝光、饱和率和纹理对比度。')
p.showPage();p.save()
import pypdfium2 as pp
doc=pp.PdfDocument(str(filename))
for j in [0,2,4]:doc[j].render(scale=1.55).to_pil().save(out/f'V4E_{j+1}.png')
print(z)







