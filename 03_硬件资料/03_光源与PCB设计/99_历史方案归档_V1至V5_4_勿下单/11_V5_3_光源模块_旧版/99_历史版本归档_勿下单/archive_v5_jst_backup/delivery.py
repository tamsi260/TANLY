from layout import *
import re
from PIL import Image,ImageDraw,ImageFont
F=Path('V5_交付');F.mkdir(exist_ok=True)
def table(name,rows):
 with (F/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
A={n:full(n) for n in [1,3]}
P,Q=A[1][3],A[3][3]
conn=[['线束','PCB1针','灯珠','电极','PCB1网络','PCB3针','PCB3网络','测试点','测点X_mm','测点Y_mm']]
LED={}
for J,p,d,pol,net,x,y in P:
 q=next(i for i in Q if i[2:4]==(d,pol))
 assert q[0]==J
 T=next(t for t in A[3][4] if t[1]==q[5] and t[2]*q[6]>0)
 assert T[0]==q[4]
 LED[d,pol]=(q[4],T[3]);conn.append([J,p,d,pol,net,q[1],q[4],T[3],T[1],T[2]])
assert len(set((i[0],i[5]) for i in conn[1:]))==28
table('01_线束压接与测点',conn)
m=[['通道','nm','第一颗','A','K','第二颗','A','K','驱动端J1针']]
for j in range(1,8):
 a,b=[l for l in leds if int(l[1])==j];L=[LED[l[0],p] for l in [a,b] for p in 'AK']
 assert [v[0] for v in L]==['V_COM','CH%d_MID'%j,'CH%d_MID'%j,'CH%d_N'%j]
 m.append([j,a[2],a[0],L[0][1],L[1][1],b[0],L[2][1],L[3][1],j+1])
table('02_逐灯测量',m)
table('03_装配定位',[['PCB','位号','型号','X_mm','Y_mm','角度_布局参考']]+[[n,ref,k,x,y,t] for n in A for ref,k,x,y,t,arr in A[n][0]])
im=Image.new('RGB',(2100,1180),'#f0f5f5');pen=ImageDraw.Draw(im)
def label(x,y,t,size=28,fill='#173c48'):
 pen.text((x,y),t,fill=fill,font=ImageFont.truetype('C:/Windows/Fonts/Dengb.ttf',size),anchor='mm')
for n in [1,3]:
 C,c,r,p,tp,silk,v=A[n];f=zipfile.ZipFile('V5_PCB%d_EDA.zip'%n)
 raw=lambda ext:f.read(next(k for k in f.namelist() if k.endswith(ext)))
 assert raw('GTL').count(b'D03')==(78 if n==1 else 74)
 assert raw('GTS').count(b'D03')+raw('GTS').count(b'G36')==(78 if n==1 else 74)
 assert sum(x.startswith(b'X') for x in raw('.DRL').splitlines())==4
 assert raw('GBL').count(b'D03')==4
 assert not errors(c)
 print(n,'clearance',min(g.distance(h) for i,(a,g,k,t) in enumerate(c) for b,h,l,u in c[:i] if a!=b))
 with zipfile.ZipFile(F/('PCB%d_Gerber_裸板评审.zip'%n),'w',zipfile.ZIP_DEFLATED) as out:
  for key in f.namelist():
   if key.endswith(('GTL','GTS','GTO','GKO','NPTH_Through.DRL')) or n==3 and key.endswith(('GBL','GBS')):out.writestr(key,f.read(key))
 # Stencil review artwork, one contour per component land, no TP
 stencil=['G04 V5 stencil review, mm, no test points*','%FSLAX45Y45*%','%MOMM*%','%ADD10C,0.1*%','D10*','G01*']
 for a,g,k,t in c:
  if t in ('wire','tp'):continue
  poly=g.buffer(-.04,join_style=2) if t.startswith('D') else g
  assert not poly.is_empty
  stencil.append('G36*')
  for j,(x,y) in enumerate(poly.exterior.coords):stencil.append('X%dY%dD0%d*'%(round((50.8+x)*1e5),round((50.8+y)*1e5),1 if j else 2))
  stencil.append('G37*')
 print('apertures',stencil.count('G36*'))
 (F/'钢网评审').mkdir(exist_ok=True)
 (F/'钢网评审'/('PCB%d.GTP'%n)).write_text('\n'.join(stencil+['M02*','']),encoding='ascii')
 X=530 if n==1 else 1525;Y=605
 def pos(x,y):return X+x*17,Y-y*17
 def shape(g,col):pen.polygon([pos(x,y) for x,y in g.exterior.coords],fill=col)
 shape(board(n),'#153e46' if n==1 else '#124e50')
 for x,y in holes:shape(Point(x,y).buffer(1.4),'#f0f5f5')
 if n==3:shape(Point(0,0).buffer(12.5),'#f0f5f5')
 for a,g,k,t in sorted(c,key=lambda z:z[-1]!='wire'):
  shape(g,('#fa8663' if a=='V_COM' else '#76bfad') if t=='wire' else '#ffda83')
 for t,x,y in silk:label(*pos(x,y),t,17,'white')
 if n==3:
  label(X,Y-20,'PCB3   /   Ø25 mm',32);label(X,Y+26,'中央通风孔',26)
  for net,x,y,t in tp:
   if t in ['T01','T14','T15','T28']:label(*pos(x,y-copysign(.98,y)),t,15,'white')
 label(X,79,('01    单面铝基灯板   /   发光面' if n==1 else '03    串联转接板   /   元件面'),39)
 label(X,1110,'14 × 3535    ·    R 12.5 mm    ·    独立引出' if n==1 else '7 路共阳    ·    28 个测点    ·    零过孔',28)
im.save(F/'双板布局.png')
im.resize((1050,590)).save('boards.png')

