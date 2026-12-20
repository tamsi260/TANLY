from design import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as ft
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as C
for k,n in [('R','Deng'),('B','Dengb')]:ft.registerFont(TTFont(k,'C:/Windows/Fonts/'+n+'.ttf'))
filename=out/'V4A_单环光源设计评审.pdf'
p=Canvas(str(filename),pagesize=(1100,780))
p.setTitle('V4A | 七通道光源与遮光装配台 • 设计评审')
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
    txt(44,38,'TANLY    /    OPTOMECHANICS      +      V4A     •     2026.12.20',13,teal,True)
    txt(1055,38,'样机评审稿     /     单位 mm     /     不按图量取尺寸',13,slate,False,'right')
    txt(44,83,title,30,ink,True);txt(44,116,sub,16,slate)
    line(44,137,1056,137,'#b8ccce')
    line(44,735,1056,735,'#b8ccce')
    txt(44,758,'保留 Board2 恒流驱动、同轴镜筒与 6 × 50 六角棒     /     需完成首件试装、温升和实拍验证',12,slate)
    txt(1055,758,'V4A      /      0'+str(i)+'    —    06',13,teal,True,'right')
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
header(1,'把内环移到外侧，分开解决直通光和腔壁透光','14 颗 LED 分为七对，各对相差 180°。更厚的 PTFE 负责混光，铝座包住整圈腔壁，入口薄片可以取出做对照。')
# Meridian at a representative LED. Holes omitted. z=0 corresponds to original shoulder.
def section(X,Y,k,compact=False):
    def v(x,z):return X+k*x,Y-k*(z-25)
    def shape(pts,color,sg=1):polygon([v(x*sg,z) for x,z in pts],color)
    for sg in (-1,1):
        shape([(3.75,25),(12,25),(12,25.9),(25.5,25.9),(25.5,50.5),(24.2,50.5),(24.2,49.5),(18.65,49.5),(18.65,33.2),(7.15,33.2),(7.15,30.3),(4.6,30.3),(4.6,28.5),(3.75,28.5)],'#92acbe',sg)
        shape([(3.65,31.5),(7,31.5),(7,33.5),(18.5,33.5),(18.5,46.5),(14.2,46.5),(14.2,46.25),(13.5,46.25),(13.5,42.5),(3,33.55),(3.65,33.55)],'#d5ece5',sg)
        shape([(13.5,46.5),(18.5,46.5),(18.5,49.5),(13.5,49.5)],'#b7e2d4',sg)
        shape([(4.5,30.3),(7,30.3),(7,31.5),(4.5,31.5)],'#536270',sg)
        shape([(6.6,48.35),(11.8,48.35),(11.8,49.5),(6.6,49.5)],orange,sg)
    for a,b,z,Z,c in [(-24,24,49.5,50.5,'#254766'),(-18,18,50.5,50.7,'#405663'),(-25.5,25.5,50.7,55,'#92acbe'),(-3,3,22,33.2,'#98d9eb'),(-14.05,14.05,46.25,46.45,'#c85519')]:
        shape([(a,z),(b,z),(b,Z),(a,Z)],c)
    for i in range(-4,5):
        x=i*6;shape([(x-.85,55),(x+.85,55),(x+.85,67),(x-.85,67)],'#92acbe')
    return v
v=section(322,605,10.1)
for i,(a,c) in enumerate([('铝座与散热盖','#92acbe'),('PTFE','#b7e2d4'),('灯珠与扩散片',orange),('石英棒','#98d9eb')]):
    rect(59+137*i,647,15,11,c);txt(81+137*i,658,a,13,ink)
txt(322,422,'Φ27',14,slate,True,'mid')
block(615,181,'01     灯珠单环化',['所有灯珠中心距轴线 9.2。轴向光先遇到腔壁。','保留原来七路共阳接口，每路只串联两颗灯珠。','斜射光仍可能进棒，因此保留扩散片试验位。'],438)
block(615,301,'02     挡住透过白壁的光',['旧入口壁厚 (20 − 15.4) / 2 = 2.3。','新入口壁厚 (37 − 27) / 2 = 5.0。','片槽处径向壁厚 4.3。铝座连续包围至板面，','出线槽底距离腔袋外缘仍有 1.35 实体金属。'],438)
block(615,443,'03     把薄片放在灯珠之后、锥段之前',['留出 3.0 的灯珠容纳深度。先对比空槽与圆对称','扩散片。只在实测有收益时保留薄片。','样机不在棒端叠加网格或端帽。'],438)
block(615,561,'04     设计边界',['剖面沿 CH5 示意，散热片投影简化。图中省略','下部镜筒接口、紧固件、线束及局部缺口。','现有棒入光端、出光端和镜筒安装基准保持不变。'],438)
note(675,'整圈发亮能证明腔壁存在透射，肉眼无法量出损失比例。金属包覆能遮挡漏光，不能保证把损失的功率全部送回石英棒。')
p.showPage()
header(2,'先锁定 550 nm 样品，再决定整板打样','每路两颗，同批次、同档位配对。选档值按数据手册的定义列出，不能把主波长直接当作成像计算的峰值波长。')
rows=[['通道','位号','推荐订货号','询价目标 / nm','典型带宽','变更说明']]
for i,(_,name,band,width,t) in enumerate(parts,1):
    rows.append(['CH'+str(i),f'D{2*i-1} / D{2*i}',leds[2*i-2][2],band,str(width)+' nm',['保留 Royal Blue 系列','统一为 LUXEON C','Cyan 分档配对','恢复缺测通道，先测驱动','平窗版，排除 -02 聚光版','直发 Amber，排除 PCA','单一红光，取消混串'][i-1]])
table(44,158,[73,94,218,245,113,269],rows,37)
block(45,493,'CH5 是采购前置条件',['SMB1N-550H 原厂规格标有 PRELIMINARY。确认供货、','批次实测谱、推荐回流条件及散热焊盘绝缘后再锁板。','封装 5 × 5.2，平窗高约 1。推荐焊盘总包络 6 × 6。','不适用原 2020 焊盘。若买不到，先暂停该版投板。'],475)
block(565,493,'验收以相机工作电流下的实测光谱为准',['原 CH5 / CH6 半高宽约 92 / 67 nm；候选典型 35 / 20 nm。','原 CH6 为 L1CU-PCA，不能照搬另一系列的典型谱。','目标为降低谱宽，不保证七个焦层等间距。重测各通道','峰值、半高宽及实际焦移后更新重建参数。'],485)
txt(45,638,'原厂文件（点击打开）',14,slate,True)
for x,v,u in [(210,'Lumileds DS144   表 2a、9、10','https://lumileds.com/wp-content/uploads/files/DS144-luxeon-c-color-line-datasheet.pdf'),(551,'Roithner SMB1N-550H   第 1、3、4 页','https://www.roithner-laser.com/datasheets/led_highsingle/smb1n-550h.pdf')]:
    txt(x,638,v,14,teal,True);p.linkURL(u,(x,136,x+310,160),relative=0)
note(675,'CH5 连续电流极限为 350 mA，不能沿用 1 A 脉冲配置。先使用限流样机配置，验证 DAC、电流波形、温升及触发暂停行为。')
p.showPage()
header(3,'PCB 机械边界与新位号','从灯珠面看，中心为原点，+X 指向出线槽，+Y 向上。位号已重排。径向角度用于定位，不能当作贴片机的器件旋转角。')
def pt(x,y):return 318+x*10.2,414-y*10.2
for r,c in [(24,ink),(18.65,slate),(13.5,teal),(9.2,'#adbfc6')]:circle(*pt(0,0),r*10.2,c)
for x,y in holes:circle(*pt(x,y),14.28,ink,'#cedae3')
for j,(x,y) in enumerate(wires,1):
    polygon([pt(*i) for i in poly(x,y,0,2,1.1)],orange);txt(*pt(x-1.8,y-.35),str(j),10,ink,True,'mid')
for c in leds:
    d,ch,_,t,x,y,*_=c
    polygon([pt(*i) for i in envelope(c)],'#ffdbb7' if ch==5 else '#b7e2d4')
    xx,yy=pt(x,y);txt(xx,yy+4,str(ch),12,ink,True,'mid')
    x1,y1=pt(*xy(15.8,t));txt(x1,y1+4,d,12,ink,True,'mid')
txt(318,417,'R 9.2',14,teal,True,'mid')
txt(318,156,'+Y',14,slate,True,'mid');txt(575,418,'+X',14,slate,True)
block(619,176,'板框与出线',['Φ48 × 1.0，双布线层绝缘金属基板，发光面白油。','4 × Φ2.8 非金属孔，节圆 Φ43.4，起角 45°，间隔 90°。','右侧 8 个焊盘从上至下，1 脚为 V_COM，2～8 脚为','CH1_N 至 CH7_N。短线转接原线束，并在座外做应力释放。'],434)
block(619,322,'电气与工艺',['V_COM → 第一颗 A/K → 第二颗 A/K → CHx_N。','CH5 阳极边朝径向外侧。按厂家焊盘及极性标记建库。','金属压紧区不得露铜，热焊盘按各自手册独立核验。','铝基板层叠、走线跨越、回流兼容性需板厂确认。'],434)
block(619,467,'布局校核',['蓝绿色为 2.4 方形预留区，橙色大框为 6 × 6 预留区。','最小框间距 0.415，至腔口最小径向余量 0.937。','CH5 预留区按焊盘计算，灯体高度按 1.15 预留。','其余灯体高度按 1.65 预留。最终以实测叠高复核。'],434)
txt(619,623,'图内数字表示通道，D 编号表示新版位号。',14,teal,True)
note(675,'DXF 仅 OUTLINE 和 NPTH 层定义机械边界。其余为参考层。尚未布线、做 DRC 或导出 Gerber，不能直接投板。')
p.showPage()
header(4,'装配台尺寸链与加工复核','装配坐标以原镜筒上端平面为 Z = 0，向散热盖为正。单件 STEP 已按整机坐标放置，导入装配时不要二次平移。')
table(44,157,[195,195,622],[['零件或界面','轴向 Z / mm','关键结构与首件要求'],
['02 主座下部','−12 至 25.9','沿用 Φ30.15 外抱箍与 Φ14.05 内止口，侧孔按 M3 底孔核验，使用尼龙头顶丝。'],
['09 石英棒','−16.8 至 33.2','对边 6，棒侧壁留空气。原 O 圈居中，不能把胶涂在全反射侧面。'],
['08 轴向弹性圈','30.3 至 31.5','原 Φ14 / Φ9 × 1.5 软圈压至 1.2。模型为压缩包络，装配时确认弹性与变形空间。'],
['01 PTFE 混光杯','31.5 至 46.5','下止口 Φ7.30，喉口 Φ6.00 位于 33.55；棒顶留 0.35。锥段高 8.95，上端 Φ27。'],
['05 扩散片','46.25 至 46.45','Φ28.10 × 0.20，槽 Φ28.40 深 0.25。防翘曲、掉屑及贴灯，先试空槽。'],
['04 PTFE 压环','46.5 至 49.5','内径 27、外径 37，与杯同轴。座孔 Φ37.30，径向名义间隙 0.15。'],
['02 铝座上部','25.9 至 50.5','外径 51，PCB 座孔 Φ48.4。出线槽宽 16，X ≥ 20。4 × M2.5 底孔 Φ2.05 深 10。'],
['06 光源板','49.5 至 50.5','压紧支承在灯面外环。走线槽侧不可有凸起压住 PCB。板厚实测后选配导热垫。'],
['07 导热垫','50.5 至 50.7','Φ36，压后 0.20。校核压缩率、电绝缘、接触印痕和 PCB 挠曲。'],
['03 散热压盖','50.5 至 67','Φ51；4 × Φ2.8 通孔，散热片避让 Φ6.5。M2.5 × 12 候选，复核有效啮合深度。']],37)
block(45,603,'首件重点',['相对旧版半径增加 1.5，高度增加 6.7。复核附近夹环、主镜筒、接插件和扳手空间。核对棒端至实际孔底的悬空间隙。','铝内壁做不透光连续围挡。压紧区保持绝缘；PTFE 光学内壁不涂黑。保留现有两道抱棒圈，装配前确认规格及压缩量。'],1008)
note(675,'STEP 为样机几何。螺纹、刀具圆角、表面处理、装配公差和实际夹紧力未定版，不能直接作为批量加工图。')
p.showPage()
header(5,'如何验证改版是否解决羽状光','每次只改一个变量。固定镜筒、样品、焦位和相机增益；拍暗场、漫反射白板和同一芯片，保存线性 FITS。')
block(45,176,'先测旧件，分清透光与羽状光',['给旧腔加可拆卸不透光外套，保持入口、出口和散热条件','不变。固定电流、曝光与探头位置，测侧向杂散光及棒端','功率。外侧变暗而羽纹不变，说明还须处理角度分布。','若要报告损失比例，应分别收集侧漏总功率与总出光。'],478)
block(565,176,'用几何计算限定结论',['取朗伯点源，直接过孔的比例约为旧内环 13.2%、旧外环','7.0%、新单环 2.1%～2.2%。新环按源至喉口 14.45～','14.95 计算，未加片。这个比例不等于整机效率。','模拟只含直达项，未计光谱、壁反射、棒内传播和镜筒。'],480)
table(44,313,[110,290,612],[['组别','光源配置','记录与判断'],['A / B','旧件裸露 / 外侧遮光','记录相同曝光下的棒端与外侧读数。排除漏光通过其他路径进入镜筒。'],['C','新腔空槽，裸棒','测各路照度、曝光倍率、饱和比例及均匀性。检查是否有明显单边亮区。'],['D / E','换 10° / 20° 圆对称扩散片','注明全角 FWHM。匹配亮度再比较羽纹，若效率大降或视觉无改善则撤片。'],['F','固定样品，光源绕轴旋转 90°','观察亮区是否随转。若不随转，再核对镜筒截光、样品倾角、焦位与成像像差。']],39)
block(45,548,'试验判据，尚未实测',['先用低电流校准并逐路调整曝光。白板中央 80% 宽高区域扣暗后，目标 CV < 5%，亮度重心偏离小于相应边长 2%，全图饱和率 < 0.1%。','另用同一芯片选定焊点周围无纹理区域，记录归一化后的亮带位置、峰值与宽度。白板通过不代表镜面样品通过。'],1008)
txt(45,641,'参考资料',14,slate,True);txt(138,641,'PTFE 厚度与可见光反射率研究',14,teal,True);p.linkURL('https://doi.org/10.1088/1748-0221/15/11/P11031',(135,132,380,159))
txt(492,641,'混光棒与角度均匀性',14,teal,True);p.linkURL('https://doi.org/10.1515/aot-2018-0051',(490,132,690,159))
note(675,'旧 ZMX 使用 6.6 × 65 棒。新版需按实际发光面、PTFE 样片反射与透射、薄片散射、6 × 50 棒以及镜筒接收角重新验证。')
p.showPage()
header(6,'亮度代价与板面反射率','每种工况 10 万条朗伯点源光线，未安装扩散片。百分比均以入口发射光通量为分母。结果只用于设计筛选。')
with (out/'光线估算_无扩散片.csv').open(encoding='utf-8-sig') as f:sim=list(csv.reader(f))[1:]
txt(45,177,'进入喉口的光通量',19,teal,True)
for i,r in enumerate(sim[3:6]):
    y=208+i*51
    txt(45,y+15,r[0],15,ink,True)
    rect(135,y,float(r[5])*7.75,20,teal);rect(135,y,float(r[4])*7.75,20,orange)
    txt(146+float(r[5])*7.75,y+16,f'{float(r[5]):.1f}%',15,ink,True)
rect(135,355,14,13,orange);txt(155,367,'直达',14);rect(230,355,14,13,teal);txt(250,367,'至少一次反射',14)
block(565,177,'光源板也参与混光',['按腔壁反射率 95%、板面有效反射率 78% 计算，','新版约 55% 的发射光在多次返回板面时损失。','优先向板厂索取白油光谱反射率、索取实际色板；','有效反射率还受灯体和焊盘覆盖面积影响。','不能把白油标称值直接当成整个板面的实测值。'],487)
txt(565,336,'项目假设来自旧版交底资料。没有用实测反射率拟合。',14,warn,True)
rows=[['结构','白壁假设','板面假设','直达喉口','喉口总量','其中 15° 内','白壁损失','板面损失']]
for r in sim[3:6]+sim[9:]:
    rows.append([r[0]]+[f'{float(r[i])*100:.0f}%' for i in (1,2)]+[f'{float(v):.2f}%' for v in r[4:9]])
table(44,392,[138,113,114,114,135,141,129,128],rows,32)
txt(44,644,'假设所有反射均为漫反射，忽略灯体遮挡及金属回返。白壁损失合并吸收和透射，不能据此估算实际侧漏率。',15,slate)
note(675,'若最暗通道达不到曝光预算，先试高反射白油与空槽，复核镜筒接收角及实测光功率，再决定是否需要缩小腔体。')
p.showPage();p.save()
print(filename)
