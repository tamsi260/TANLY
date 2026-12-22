from PIL import Image,ImageDraw,ImageFont
a=Image.open('assembly.png');e=Image.open('explosion.png')
im=Image.new('RGB',(3200,1540),'white')
im.paste(a.resize((620,856),1),(10,324));im.paste(e.resize((2510,644),1),(669,420))
d=ImageDraw.Draw(im)
def txt(x,y,t,z,c='#18364d',anchor='lm'):
 d.text((x,y),t,font=ImageFont.truetype('msyh.ttc',z),fill=c,anchor=anchor)
txt(58,86,'V5.4    /    七波段显微光源',56)
txt(3124,86,'14 × 3535 LED     ·     7 CHANNELS',35,'#007d7c','rm')
d.line((55,162,3135,162),'#a7b9bf',3)
txt(60,236,'(a)  装配状态',40);txt(705,236,'(b)  沿光轴分解',40)
for i,(x,y,s) in enumerate([(135,113,'外罩'),(280,250,'紧固件'),(406,142,'PCB3'),(518,250,'支撑柱'),(587,157,'散热鳍片'),(712,234,'导热垫'),(786,150,'铝基灯板与 LED'),(864,244,'压圈'),(925,162,'扩散片'),(1009,237,'PTFE 反射腔'),(1082,176,'弹簧'),(1210,222,'光源座'),(1400,194,'六角石英棒'),(642,33,'FFC 排线')]):
 X=669+int(x*2510/1520);Y=420+int(y*644/390)
 L=(340 if i%2==0 else 1150)
 if i==13:L=270
 d.line((X,Y,X,L+(36 if L<500 else -36)),'#007d7c',3);d.ellipse((X-7,Y-7,X+7,Y+7),fill='#007d7c')
 txt(X,L,s,32,anchor='mm')
d.line((55,1295,3135,1295),'#a7b9bf',2)
txt(60,1370,'装配图保留原位置。爆炸图展开 44 个实体，排线向两侧移出，间距仅用于展示。',34)
txt(60,1455,'内部审图用   /   颜色用于区分零件，灯珠及连接器沿用 CAD 简化外形。',30,'#496273')
im.save('V54.png');im.resize((1120,539),1).save('preview.png')
