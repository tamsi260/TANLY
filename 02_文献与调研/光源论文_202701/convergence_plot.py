from pathlib import Path
import numpy as np,csv
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).parent/'API_run'/'收敛测试'
rows=[];maps=[]
for tag in ['18万','1M','5M','10M']:
 def read(j):
  file=p.parent/f'matchedD{j}.csv' if tag=='18万' else p/f'{tag}_D{j}.csv'
  return np.loadtxt(file,delimiter=',')
 a=read(9);b=read(8)
 assert a.shape==b.shape==(80,80)
 for j,v,size in [(8,b,7),(9,a,8)]:
  np.savetxt(p/f'{tag}_D{j}_W_cm2.csv',v/(size/800)**2,delimiter=',')
 maps.append(a/a[30:50,30:50].mean())
 q=a[25:55,25:55].reshape(10,3,10,3).sum((1,3))
 y,x=np.indices((10,10))-4.5
 def cv(z):return 100*z.std()/z.mean()
 rows.append([tag,1000*b.sum(),1000*a.sum(),cv(q),cv(q[x*x+y*y<=25]),cv(a[25:55,25:55])])
print(rows)
with open(p/'summary.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['发射总数','D8_mW','D9_mW','3mm方形CV%_0.3mm','3mm圆形CV%_0.3mm','3mm方形CV%_0.1mm']);w.writerows(rows)

S=2
im=Image.new('RGB',(1440*S,850*S),'white');d=ImageDraw.Draw(im)
ink='#122C43';gray='#4C6578';colors=['#48649D','#C55824','#008278']
def txt(x,y,t,z=18,c=ink,b=False,anchor='lm'):
 d.text((x*S,y*S),t,font=ImageFont.truetype('msyhbd.ttc' if b else 'msyh.ttc',z*S),fill=c,anchor=anchor)
def line(x,y,u,v,c='#DCE4EA',w=1):d.line((x*S,y*S,u*S,v*S),c,int(w*S))
def rect(x,y,u,v,c):d.rectangle((x*S,y*S,u*S,v*S),c)
txt(40,48,'石英棒出口光场随追迹光线数的变化',32,ink,True)
txt(1400,48,'V5.3   /   525 nm   /   D9',21,gray,False,'rm')
txt(40,96,'8 × 8 mm 窗口，80 × 80 原始像素，未平滑。各自以中心 2 × 2 mm 均值归一化，共用色标。',19,gray)
pal=np.array([[9,18,49],[37,59,126],[16,128,153],[38,186,149],[170,220,107],[255,226,83],[255,247,212]])
limit=2.0
def heat(a):
 return Image.fromarray(np.stack([np.interp(a/limit,np.linspace(0,1,len(pal)),v) for v in pal.T],-1).astype('uint8'))
names=['科勒照明 · 优化前','科勒照明 · 共轭优化后','自研复合匀光']
for i,(v,name) in enumerate(zip(maps,['18 万','100 万','500 万','1000 万'])):
 x=40+350*i
 txt(x+155,150,name,23,ink,True,'mm')
 im.paste(heat(v[::-1]).resize((620,620),Image.Resampling.NEAREST),(x*S,180*S))
im.paste(heat(np.linspace(0,limit,1200)[None,:]).resize((1200,28)),(420*S,520*S))
txt(400,527,'0',17,gray,False,'rm');txt(1040,527,'≥ 2',17,gray)
for i,label in enumerate(['D9 功率','3 mm 方形 CV','Φ3 mm 圆形 CV']):
 y=584+i*56
 rect(35,y-24,1400,y+24,['#EFF5FA','#FAFAFA','#EFF5FA'][i])
 txt(51,y,label,18)
 for k,row in enumerate(rows):txt(260+350*k,y,f'{row[i+2]:.3f} mW' if i==0 else f'{row[i+2]:.2f}%',21,colors[2],True,'mm')
txt(40,768,'CV 按 0.3 mm 合并格计算，圆形区按格中心筛选。每档单次追迹，启用偏振与散射，关闭分裂，忽略追迹错误。',18,gray)
txt(40,809,'本图检查数值采样稳定性，未评估样面均匀性或系统效率。',18,gray)
im.save(p/'D9.png');im.resize((864,510)).save(p/'preview.png')

