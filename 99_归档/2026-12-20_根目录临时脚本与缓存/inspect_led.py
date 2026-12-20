import glob,zipfile,json,collections
z=zipfile.ZipFile(glob.glob('03*/**/Pro*.epro2',recursive=True)[0])
s=z.read(z.namelist()[2]).decode()
docs={}
for l in s.split('\n'):
 if '||' not in l:continue
 x,y=l.strip()[:-1].split('||',1);a=json.loads(x);b=json.loads(y) if y.endswith('}') else {}
 if a['type']=='DOCHEAD':d=docs[b['uuid']]=[]
 d.append((a,b,l))
pcbs=[d for d in docs.values() if d[0][1]['docType']=='PCB']
d=pcbs[0]
def rows(t,D=d):return [(a,b) for a,b,l in D if a['type']==t]
import math,sys
sys.path.insert(0,'.mcgeom')
pads=[]
for a,c in rows('COMPONENT'):
 idc=a['id']
 attrs={b['key']:b['value'] for _,b in rows('ATTR') if b['parentId']==idc}
 fp=docs[attrs['Footprint']]
 nets={json.loads(h['id'])[3]:v['padNet'] for h,v in rows('PAD_NET') if idc in h['id']}
 t=math.radians(c['angle']);u,v=math.cos(t),math.sin(t)
 for h,b in rows('PAD',fp):
  X,Y=b['centerX'],b['centerY'];p=b['defaultPad']
  pads.append([nets[h['id']],c['x']-2000+X*u-Y*v,c['y']-2000+X*v+Y*u,p['width']/2,p['height']/2,u,v,attrs['Designator'],b['num']])
for _,b in rows('PAD'):pads.append(['hole',b['centerX']-2000,b['centerY']-2000,55,55,1,0,b['num'],''])
import shapely as sh,numpy as np
from shapely.geometry import Point,LineString,Polygon
items=[];vias=[];traces=[]
for n,x,y,w,h,u,v,r,num in pads:
 g=Point(x,y).buffer(55) if n=='hole' else Polygon([(x+a*w*u-b*h*v,y+a*w*v+b*h*u) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
 items.append((n,g,0 if n=='hole' else 1))
for a,b in rows('VIA'):
 x,y=b['centerX']-2000,b['centerY']-2000
 n=b['netName'];items.append((n,Point(x,y).buffer(b['viaDiameter']/2),0));vias.append((n,x,y))
for a,b in rows('LINE'):
 n=b['netName'];L=LineString([(b[p+'X']-2000,b[p+'Y']-2000) for p in ['start','end']])
 items.append((n,L.buffer(b['width']/2),b['layerId']))
 if b['layerId']==1:traces.append((n,L))
nets=sorted(set(n for n,x,y in vias))
from pathlib import Path
import csv,uuid
folder=Path(z.filename).parent/'PCB1_同侧双层铝基板'
folder.mkdir(exist_ok=True)
title='PCB1_双层铝基_零跳线'
points={}
extras=[]
for n in ['CH7_M1','CH4_N','CH6_MID','CH4_MID']+[n for n in nets if n not in ('CH7_M1','CH4_N','CH6_MID','CH4_MID')]:
 obstacles=sh.union_all([g for m,g,k in items if k!=2 and m!=n])
 keep=sh.union_all([g for m,g,k in items[:177] if k!=2]+[sh.box(385,-420,800,420),sh.box(-70,710,100,820)]+[Point(x,y).buffer(70) for x,y,*_ in points.values()]+[Point(b['x']-2000,b['y']-2000).buffer(41) for a,b in rows('ATTR') if b['valueVisible']])
 choices=[]
 for m,x,y in vias:
  if m!=n or math.hypot(x,y)<265:continue
  for ang in range(0,360,15):
   t=math.radians(ang)
   for step in range(50,341,10):
    X=round(x+step*math.cos(t),3);Y=round(y+step*math.sin(t),3);r=math.hypot(X,Y)
    if r<430 or r>764:continue
    pt=Point(X,Y)
    if keep.distance(pt)<36 or obstacles.distance(pt)<36:continue
    L=LineString([(x,y),(X,Y)])
    if L.distance(obstacles)<14:break
    for side in [1,-1]:
     label=sh.box(X-41,Y+side*52-20,X+41,Y+side*52+20)
     if label.distance(keep)<4 or max(math.hypot(*p) for p in label.exterior.coords)>820:continue
     choices.append((step+max(0,540-r)*2+(0 if ang%45==0 else 20),X,Y,x,y,side))
    if r>540:break
 if n=='CH4_N':choices=[(0,355,-32,343.87,-92.14,1.85)]
 _,X,Y,x,y,side=min(choices);points[n]=(X,Y,x,y,side)
 items.extend([(n,Point(X,Y).buffer(24),1),(n,LineString([(x,y),(X,Y)]).buffer(5),1)])
print([(n,round(x),round(y)) for n,(x,y,*_) in points.items()])
assert len(points)==18
for j,(n,g,k) in enumerate(items[962:],962):
 assert min(g.distance(h) for m,h,r in items[:j] if m!=n and r!=2)>7
def rec(a,b):
 return json.dumps(a,separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|'
lines=[l for a,b,l in d]
ticket=d[0][0]['ticket']
def add(t,b):
 global ticket
 ticket+=1;lines.append(rec(dict(type=t,ticket=ticket,id=uuid.uuid4().hex[:16]),b))
ids={n:'T%02d'%(i+1) for i,n in enumerate(['V_COM']+sorted(n for n in nets if n not in ['TH_PAD','V_COM'])+['TH_PAD'])}
for n,(X,Y,x,y,side) in points.items():
 add('PAD',dict(rows('PAD')[0][1],netName=n,layerId=1,num=ids[n],centerX=X+2000,centerY=Y+2000,hole=None,defaultPad=dict(padType='ELLIPSE',width=48,height=48),plated=True,topPasteExpansion=-1000,topSolderExpansion=2))
 add('LINE',dict(rows('LINE')[0][1],netName=n,startX=round(x+2000,3),startY=round(y+2000,3),endX=X+2000,endY=Y+2000,width=10))
 add('STRING',dict(rows('STRING')[0][1],x=X+1974,y=round(Y+1987+side*52,3),text=ids[n],fontSize=26,strokeWidth=4))
lines[0]=rec(dict(d[0][0],ticket=ticket+1),d[0][1])
old='\n'.join(l for a,b,l in d)
assert s.count(old)==1
new=s.replace(old,'\n'.join(lines))
dest=folder/(title+'.epro2')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as f:
 for key in z.namelist():
  data=z.read(key)
  if key.endswith('.epru'):data=new.encode();key=title+'.epru'
  elif key=='project2.json':data=json.dumps(dict(json.loads(data),title=title,description='PCB1: two copper layers on one side of aluminum. L2 is internal. See fab notes.'),ensure_ascii=False).encode()
  f.writestr(key,data)
with zipfile.ZipFile(dest) as f:
 assert not f.testzip()
 read=f.read(title+'.epru').decode()
 assert '\n'.join(l for a,b,l in pcbs[1]) in read and all(l in read for a,b,l in d[1:])
def table(name,head,vals):
 with open(folder/(name+'.csv'),'w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(head);w.writerows(vals)
table('测点坐标',['编号','网络','相对圆心X_mm','相对圆心Y_mm'],[[ids[n],n,round(points[n][0]*.0254,4),round(points[n][1]*.0254,4)] for n in ids])
table('逐灯测量',['灯珠','1脚网络','1脚测点','3脚网络','3脚测点','散热测点'],[[pads[i][7],pads[i][0],ids[pads[i][0]],pads[i+2][0],ids[pads[i+2][0]],ids['TH_PAD']] for i in range(0,48,3)])
print(dest)

