from PIL import Image,ImageDraw,ImageFont
import numpy as np
from pathlib import Path
p=Path(__file__).parent/'API_run'
A=np.array([np.loadtxt(p/(s+'.csv'),delimiter=',') for s in ['K0','K','matchedD9']])
B=A/A[:,30:50,30:50].mean((1,2))[:,None,None]
H=B.reshape(3,40,2,40,2).mean((2,4))
print(H.max(),B[:,38:42].mean(1).max())
S=2
im=Image.new('RGB',(1440*S,1230*S),'white');d=ImageDraw.Draw(im)
ink='#122C43';gray='#4C6578';colors=['#48649D','#C55824','#008278']
def txt(x,y,t,z=18,c=ink,b=False,anchor='lm'):
 d.text((x*S,y*S),t,font=ImageFont.truetype('msyhbd.ttc' if b else 'msyh.ttc',z*S),fill=c,anchor=anchor)
def line(x,y,u,v,c='#DCE4EA',w=1):d.line((x*S,y*S,u*S,v*S),c,int(w*S))
def rect(x,y,u,v,c):d.rectangle((x*S,y*S,u*S,v*S),c)
txt(45,43,'科勒照明优化前后与复合匀光的光场对比',34,ink,True)
txt(1395,44,'525 nm   /   每组发射 18 万条光线',20,gray,False,'rm')
txt(46,92,'各图以自身中心 2 × 2 mm 区域均值为 1，共用色标。热图按 2 × 2 像素取均值，每格 0.2 mm。',19,gray)
pal=np.array([[9,18,49],[37,59,126],[16,128,153],[38,186,149],[170,220,107],[255,226,83],[255,247,212]])
limit=max(1.5,np.ceil(H.max()*10)/10)
def heat(a):
 return Image.fromarray(np.stack([np.interp(a/limit,np.linspace(0,1,len(pal)),v) for v in pal.T],-1).astype('uint8'))
names=['科勒照明 · 优化前','科勒照明 · 共轭优化后','自研复合匀光']
for i,x in enumerate([75,525,975]):
 txt(x+180,147,names[i],24,colors[i],True,'mm')
 txt(x+180,181,['照明面  S10','照明面  S10','石英棒出口  D9'][i],17,gray,False,'mm')
 im.paste(heat(H[i,::-1]).resize((720,720),Image.Resampling.NEAREST),(x*S,205*S))
 for j in range(5):
  txt(x+90*j,586,str(j*2-4),16,gray,False,'mm');txt(x-13,205+90*j,str(4-j*2),16,gray,False,'rm')
 txt(x+180,616,'X / mm',16,gray,False,'mm')
txt(16,382,'Y',17)
im.paste(heat(np.linspace(0,limit,1200)[None,:]).resize((1200,32)),(420*S,649*S))
txt(75,657,'相对强度',18,ink,True)
for j in range(4):txt(420+j*200,682,f'{limit*j/3:.2f}',15,gray,False,'mm')
line(45,709,1395,709)
txt(52,749,'中心水平剖面',23,ink,True)
txt(52,786,'中央 0.4 mm 宽条带取均值，横向步长 0.1 mm',16,gray)
txt(783,749,'不同区域的均匀性',23,ink,True)
txt(783,786,'CV 越低越均匀   /   同一行采用相同网格',16,gray)
for j in range(4):
 y=1040-j*70;line(92,y,700,y);txt(80,y,f'{j*.5:.1f}',16,gray,False,'rm')
for j in range(5):txt(92+152*j,1063,str(j*2-4),16,gray,False,'mm')
txt(396,1092,'X / mm',16,gray,False,'mm')
for i,v in enumerate(B[:,38:42].mean(1)):
 d.line([((92+(j+.5)*7.6)*S,(1040-h*140)*S) for j,h in enumerate(v)],colors[i],4)
for i,t in enumerate(['优化前','优化后','复合匀光']):txt(1035+135*i,830,t,18,colors[i],True,'mm')
for j,(k,b,t) in enumerate([(10,2,'2 mm 方形'),(15,3,'3 mm 方形'),(20,4,'4 mm 方形'),(15,3,'Φ3 mm 圆形')]):
 q=A[:,40-k:40+k,40-k:40+k].reshape(3,10,b,10,b).sum((2,4))
 y,x=np.indices((10,10))-4.5
 q=q[:,x*x+y*y<=25] if j==3 else q.reshape(3,-1)
 cv=q.std(1)/q.mean(1)*100
 print(cv)
 y=877+56*j
 if j%2==0:rect(773,y-26,1390,y+26,'#F0F5F8')
 txt(790,y,t,18)
 for i,n in enumerate(cv):txt(1035+135*i,y,f'{n:.2f}%',20,colors[i],True,'mm')
rect(0,1123,1440,1230,'#EAF1F5')
txt(47,1154,'比较范围    两路评价面、接收角和光源分布不同，仅比较归一化形状。方形区按 10 × 10 格统计，圆形区按格中心筛选。',18,ink)
txt(47,1193,'数据限制    自研支路启用了忽略追迹错误，且存在采样噪声。图中差异不能直接推断显微样面的均匀性或光效率。',18,gray)
im.save(p/'光场对比.png');im.resize((960,820)).save(p/'预览.png')

