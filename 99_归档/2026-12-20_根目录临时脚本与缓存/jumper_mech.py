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
import shapely as sh, numpy as np,cmath
from shapely.geometry import Point,Polygon,LineString
def rot(a):return cmath.exp(1j*math.radians(a))
def pt(z):return round(z.real,3),round(z.imag,3)
shapes=[];tracks=[];ends=[]
for n,x,y,w,h,u,v,r,num in pads:
 g=Point(x,y).buffer(55) if n=='hole' else Polygon([pt(x+y*1j+(a*w+1j*b*h)*(u+1j*v)) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
 shapes.append((n,g,r+num))
def route(n,P,w=4.3):
 L=list(map(pt,P));tracks.append([n,L,w]);shapes.append((n,LineString(L).buffer(w/2),str(len(tracks))))
def led(a,inner=False):
 return sorted([p for p in pads[:48] if abs((p[1]+1j*p[2])/rot(a)- (92 if inner else 222))<33],key=lambda p:math.hypot(p[1],p[2]))
for a in range(0,360,30):
 A=rot(a);B=rot(a+15)
 i,t,o=led(a)
 q=led(a//90*90+45,True)[[0,2,1][a//30%3]]
 Z=rot(a//90*90+45)
 pre=[[63*Z,(63-52j)*Z,114*B],[122*Z],[92*Z,(92+51j)*Z,128*B]][a//30%3]
 for p,P,offset in [(q,pre+[181*B,(211+9.2j)*B],9.2),(i,[194*A,(194+45j)*A,211*B],0),(t,[222*A,(222+44j)*A],-9.2),(o,[252*A],None)]:
  angle=a if offset==None else a+15+offset*7.5/9.2
  deg=angle if angle<180 else angle-360
  side=1 if deg>=0 else -1
  k=abs(deg)/7.5
  D=side*(63+(k-(side<0))*234/47)
  L=P+([] if offset==None else [(264+offset*1j)*B])
  for step in range(11):
   r=290+step*14
   L.append(r*rot(deg+(D-deg)*step/12))
  E=575*rot(D)
  route(p[0],L+[E]);ends.append([p[0],*pt(E)])
def check():
 errors=[]
 for k,(n,g,r) in enumerate(shapes):
  for m,h,s1 in shapes[:k]:
   if m!=n and g.distance(h)<4.1:errors.append((r,s1,round(g.distance(h),2)))
 print(len(errors),errors[:30])
for n,x,y,*_ in pads[48:58]:
 if n!='TH_PAD':
  k=round(abs(y)/78.74-.5);side=1 if y>0 else -1
  X=345+15*k;Y=side*(380+46*k)
  route(n,[x+1j*y,X+1j*y,X+1j*(Y-side*36),X-36+1j*Y],8);ends.append([n,X-36,Y])
for n,x,y in ends:shapes.append((n,Point(x,y).buffer(17),'TP'+str(ends.index([n,x,y])+1)))
check()
def E(i):return complex(*ends[i-1][1:])
def theta(i):return math.degrees(cmath.phase(E(i)))%360
def arc(R,a,b):
 return [R*rot(v) for v in np.linspace(a,b,int(abs(b-a)/3)+2)]
def bus(n,I,R):
 for j in I:route(n,[E(j),R*rot(theta(j))],14)
 route(n,arc(R,min(map(theta,I)),max(map(theta,I))),16)
bus('V_COM',[4,8,5,12,13,18,24],643)
bus('TH_PAD',[11,9,15],617)
bus('TH_PAD',[i+1 for i,(n,x,y) in enumerate(ends[:48]) if n=='TH_PAD' and theta(i+1)>165],643)
route('V_COM',[E(56),520-518j,578-460j,578+402j,470+465j,663*rot(47)]+arc(663,47,58)[1:]+[643*rot(63)],16)
route('TH_PAD',[643*rot(297),415-572j,520-572j,645-420j,710-366j,710+366j],14)
check()
for i in [80,81]:print(shapes[61+i][1].distance(Point(326,699)))
