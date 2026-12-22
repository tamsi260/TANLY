from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import MSO_SHAPE,MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.dml.color import RGBColor
from PIL import Image,ImageDraw,ImageFont
P=Presentation();P.slide_width=Pt(1120);P.slide_height=Pt(540)
S=3;ink='18364B';teal='007F80';white='FFFFFF'
names=['','防护外罩','紧固螺钉','驱动板接口 J1','PCB3 转接板','支撑柱','FFC 排线','散热鳍片','导热垫','铝基灯板','3535 LED × 14','固定压圈','匀光扩散片','PTFE 反射腔','弹簧','光源座','六角石英棒']
def pt(x):return Pt(x)
def col(c):return RGBColor.from_string(c)
def text(x,y,t,size=14,c=ink,b=False):
 w=max(30,len(t)*size*1.09+6)
 a=s.shapes.add_textbox(pt(x-w/2),pt(y-size),pt(w),pt(size*2))
 f=a.text_frame;f.margin_left=f.margin_right=f.margin_bottom=f.margin_top=0;f.vertical_anchor=MSO_ANCHOR.MIDDLE;f.word_wrap=False
 p=f.paragraphs[0];p.alignment=PP_ALIGN.CENTER;r=p.add_run();r.text=t;r.font.name='Microsoft YaHei';r.font.size=pt(size);r.font.bold=b;r.font.color.rgb=col(c)
 d.text((x*S,y*S),t,font=ImageFont.truetype('msyhbd.ttc' if b else 'msyh.ttc',round(size*S)),fill='#'+c,anchor='mm')
def dot(x,y,r,c):
 a=s.shapes.add_shape(MSO_SHAPE.OVAL,pt(x-r),pt(y-r),pt(2*r),pt(2*r));a.fill.solid();a.fill.fore_color.rgb=col(c);a.line.fill.background();a.shadow.inherit=False
 d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),fill='#'+c)
def line(x,y,u,v,c=teal):
 a=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,pt(x),pt(y),pt(u),pt(v));a.line.color.rgb=col(c);a.line.width=pt(1)
 d.line((x*S,y*S,u*S,v*S),fill='#'+c,width=3)
def marker(n,x,y,u,v):
 line(x,y,u,v);dot(x,y,3.5,white);dot(x,y,2.5,teal);dot(u,v,11,teal);text(u,v-.4,'%02d'%n,11,white,True)
def page(t,img,x,y,w):
 global im,d,s
 im=Image.new('RGB',(1120*S,540*S),'white');d=ImageDraw.Draw(im);s=P.slides.add_slide(P.slide_layouts[6])
 a=Image.open(img+'.png');im.paste(a.resize((round(w*S),round(w*S*a.height/a.width)),1),(x*S,y*S));s.shapes.add_picture(img+'.png',pt(x),pt(y),width=pt(w))
 text(176,32,'V5.4   /   七波段光源   ·   '+t,20,ink,True);text(964,32,'14 × 3535 LED    /    7 CHANNELS',13,teal,True);line(30,60,1090,60,'BDD0D6')
def save(k):
 im.save(k+'.png');im.resize((1120,540),1).save(k+'_small.png')
page('三维装配','assembly',405,72,310)
for n,x,y,left in [(1,88,99,1),(6,78,186,1),(15,110,258,1),(3,237,51,0),(4,242,71,0),(7,212,131,0),(16,179,451,0)]:
 X=405+x*310/360;Y=72+y*310/360;u=312 if left else 808;v={3:100,4:156,7:217,16:451}.get(n,Y)
 marker(n,X,Y,u,v);text(207 if left else 913,v,names[n],17,ink,True)
save('V54_assembly_labels')
page('爆炸图','explosion',0,132,1120)
for n,x,y,u,up in [(1,122,119,90,1),(2,279,249,180,0),(3,362,164,270,1),(4,409,159,327,0),(5,522,248,404,0),(6,644,37,461,1),(7,596,137,366,1),(8,711,244,537,0),(9,775,151,556,1),(10,802,202,638,0),(11,861,156,641,1),(12,924,236,737,0),(13,1008,155,761,1),(14,1082,208,842,0),(15,1199,147,898,1),(16,1397,192,1018,0)]:
 marker(n,x*1120/1520,132+y*1120/1520,u,115 if up else 449)
 text(u,87 if up else 478,names[n],13,ink,True)
text(560,516,'按光轴分解   /   两条 FFC 向两侧移出   /   零件间距仅用于展示',12,teal)
save('V54_explosion_labels')
P.save('V54_labels.pptx')

