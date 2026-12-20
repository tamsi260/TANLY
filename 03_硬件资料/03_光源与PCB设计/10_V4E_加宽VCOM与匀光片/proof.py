from layout import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from math import acos,degrees
fm.registerFont(TTFont("D","C:/Windows/Fonts/Deng.ttf"))
p=Canvas(str(out/'1比1_实物试放.pdf'),pagesize=A4)
p.scale(mm,mm);p.setTitle('V4E 1:1 试放图')
def text(x,y,h,s):
 p.setFont("D",h);p.setFillColorRGB(.06,.18,.22);p.drawString(x,y,s)
text(18,273,6,'V4E    /    3535 灯面正视试放图')
text(18,261,3.7,'A4 实际大小 / 100% 打印，禁用适应纸张。先量基准线。仅供核对器件，不能用于曝光制板。')
p.setLineWidth(.15)
for x,y,X,Y in [(22,245,122,245),(22,243,22,247),(122,243,122,247),(183,245,183,145),(181,245,185,245),(181,145,185,145)]:p.line(x,y,X,Y)
text(59,247,3,'100.00 mm');text(153,142,3,'Y   100.00 mm')
def poly(pts,fill):
 q=p.beginPath();q.moveTo(*pts[0])
 for v in pts[1:]:q.lineTo(*v)
 q.close();p.drawPath(q,fill=fill,stroke=1-int(fill))
for i,X in enumerate([54,134]):
 p.saveState();p.translate(X,199);p.setLineWidth(.09)
 t=degrees(acos(-26/28));g=degrees(__import__("math").asin(11/28));poly([xy(28,-t+(t-g)*u/500) for u in range(501)]+[(35,-11),(35,11)]+[xy(28,g+(t-g)*u/500) for u in range(501)],0)
 for x,y in holes:p.circle(x,y,1.4)
 if i==0:
  for _,w,pts in tracks:
   p.setLineWidth(w);p.setLineCap(1)
   for a,b in zip(pts,pts[1:]):p.line(*a,*b)
 p.setLineWidth(.08)
 for d,j,n,pts in pads:
  p.setFillColorRGB(.05,.18,.22);poly(pts,1)
 if i:
  p.setStrokeColorRGB(.83,.2,.1)
  for b in body:poly(list(b.exterior.coords),0)
  p.circle(0,0,19)
 p.restoreState()
text(29,161,3.5,'01    铜线与焊盘   1:1');text(106,161,3.5,'02    灯体、腔口与焊盘   1:1')
text(18,128,4.2,'03    焊盘核对   10:1 放大，外侧为右方')
p.saveState();p.translate(53,89);p.scale(10,10)
for d,j,n,pts in pads:
 if d=='D1':
  p.setFillColor(HexColor('#a5b6c2' if j==3 else '#185966'));poly([(x-R,y) for x,y in pts],1)
p.setStrokeColorRGB(.9,.25,.1);p.setLineWidth(.01);p.rect(-1.725,-1.725,3.45,3.45)
p.restoreState()
text(31,59,3.3,'2 / A     散热岛     1 / K')
for j,s in enumerate(['商家外形图给出 3.45 × 3.45，高 2.00。','首件用二极管档复核 1 脚 K、2 脚 A。','中心热焊盘逐颗隔离，不接铝背或共阳。','需核对电极与中心焊盘是否等电位。','所有 LED 负极朝外，正极朝圆心。','平边朝镜筒，PH2.0 插口向右。','从下到上第 1 个为共阳，其他为分路回线。']):text(91,111-8*j,3.6,s)
text(18,30,3.4,'按卖家截图重建的试验焊盘。先索取原始推荐焊盘与钢网图核对，再确认贴片及加工。')
p.showPage();p.save()






