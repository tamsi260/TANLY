from pathlib import Path
from math import cos,sin,radians,hypot,atan2,pi
import csv
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import unary_union
out=Path(__file__).resolve().parent
source=next(out.parent.glob("03_*6x50*/01_*"),out/'CAD_inputs')
def xy(r,t):return r*cos(radians(t)),r*sin(radians(t))
def rot(x,y,t):
 a,b=xy(1,t);return (a*x-b*y,b*x+a*y)
R=16.2;step=180/7;pitch=.435; trunk=.42
def theta(i):return (i-6)*step
holes=[xy(25.6,t) for t in range(45,360,90)]
wires=[(26.375,7-i*2) for i in range(8)]
# columns 0,2,...12 = F, 1,3,...13 = S. Router uses a reflected frame, then restores old J1 bottom-to-top order.
sorder=[12,11,9,7,5,3,1,13]
def channel(i):
 k=sorder.index(i)
 return k
bands=[('450-455','宝石蓝',3.2,3.4),('470-480','冰川蓝',3.2,3.4),('490-500','碧青',3,3.2),('520-525','嫩翠绿',2.9,3.1),('550-555','黄绿色',2.6,2.8),('590-595','金丝黄',2.2,2.4),('640-645','深红',2.2,2.4)]
V='V_COM'
N=lambda ch:f'CH{ch}_N'
M=lambda ch:f'CH{ch}_MID'
leds=[];pads=[];tracks=[];body=[]
# LED local x is radially outward (K), local y tangential.
for i in range(14):
 t=theta(i);ch=channel(i if i%2 else (i+7)%14)
 d='D'+str(2*ch-1+i%2);a,k=(M(ch),N(ch)) if i%2 else (V,M(ch))
 x,y=xy(R,t);leds.append((d,ch,bands[ch-1][0],t,x,y,a,k))
 body.append(Polygon([rot(R+u,v,t) for u,v in [(-1.725,-1.725),(1.725,-1.725),(1.725,1.725),(-1.725,1.725)]]))
 for num,net,sign in [(1,k,1),(2,a,-1),(3,'TH_'+d,0)]:
  if sign:
   pts=[(.925,-1.7),(1.65,-1.7),(1.65,-.5),(1.825,-.5),(1.825,.5),(1.65,.5),(1.65,1.7),(.925,1.7)]
   pts=[(sign*u,v) for u,v in pts]
  else:pts=[(-.55,-1.85),(-.3,-1.85),(-.3,-2.3),(.3,-2.3),(.3,-1.85),(.55,-1.85),(.55,1.85),(.3,1.85),(.3,2.3),(-.3,2.3),(-.3,1.85),(-.55,1.85)]
  pads.append((d,num,net,[rot(R+u,v,t) for u,v in pts]))
for j,(x,y) in enumerate(wires):
 ch=0 if j==0 else channel(sorder[j])
 pads.append(('J1',j+1,N(ch) if ch else V,[(x+u,y+v) for u,v in [(-1.5,-.45),(1.5,-.45),(1.5,.45),(-1.5,.45)]]))
# Each series path takes seven gaps from F to the opposite S. V_COM goes from S(5) to F(12).
paths={M(channel((i+7)%14)):list(range(i,i+8)) for i in range(0,14,2)}
paths[V]=list(range(5,13))
G=[[] for _ in range(14)];C=[[] for _ in range(14)]
for net,cols in paths.items():
 for j,i in enumerate(cols):
  rank=j
  if 0<j<len(cols)-1:C[i%14].append((rank,net))
  if j<len(cols)-1:G[i%14].append((rank,net))
def lane(seq,n):return [k for r,k in sorted(seq)].index(n)
def shift(seq,n):
 if V not in [k for _,k in seq]:return 0
 return (trunk-.22)*(.5 if n==V else int(lane(seq,n)>lane(seq,V)))
def lateral(i,n):
 seq=G[i%14];return ((lane(seq,n)-(len(seq)-1)/2)*pitch+shift(seq,n)-((trunk-.22)/2 if V in [k for r,k in seq] else 0))*(1 if i%2==0 else -1)
def bend(i,n,r,right):
 # intersection with the shared corridor of fixed tangential coordinate
 a,b=xy(1,step/2)
 h=lateral(i if right else i-1,n)
 return rot(r,(h+(1 if right else -1)*r*b)/a,theta(i))
def route(net,w,points):
 points=[tuple(round(z,5) for z in p) for p in points]
 tracks.append((net,w,points))
for net,cols in paths.items():
 q=[]
 for j,i in enumerate(cols):
  if j==0 or j==len(cols)-1:
   r=R+((-4.7 if not j else 3.78) if net==V else (1.30 if not j else -1.30))
  else:
   seq=C[i%14];idx=lane(seq,net)
   r=shift(seq,net)-(0 if i%2==0 or V not in [k for _,k in seq] else trunk-.22)+R+(2.25+idx*pitch if i%2==0 else -(2.25+(len(seq)-1-idx)*pitch))
  if j==0:q.append(xy(r,theta(i)))
  else:q.append(bend(i,net,r,False))
  if j<len(cols)-1:q.append(bend(i,net,r,True))
  else:q.append(xy(r,theta(i)))
 route(net,trunk if net==V else .22,q)
# common inner tree
for i in range(0,14,2):route(V,.80,[(0,0),xy(R-1.30,theta(i))])
route(V,.8,[(0,0),xy(R-4.7,theta(5))])
for j,i in enumerate(sorder):
 y=wires[j][1]
 t=theta(i) if i!=13 else -180.
 r=21.22+(.62 if j==0 else .56)*(3-j if j<4 else j-4)
 t2=180/pi*__import__('math').asin(y/r)
 nn=int(abs(t-t2)/2)+1
 route(V if j==0 else N(j),.60 if j==0 else .34,[xy(R+(3.78 if j==0 else 1.30),t)]+[xy(r,t+(t2-t)*z/nn) for z in range(nn+1)]+[wires[j]])
# Match old Board1's physical J1 orientation (pin 1 below, with the lamp face up).
def flip(points):return [(u,-v) for u,v in points]
wires=flip(wires)
leds=[(d,ch,b,-t,x,-y,a,k) for d,ch,b,t,x,y,a,k in leds]
pads=[(d,j,n,flip(pts)) for d,j,n,pts in pads]
tracks=[(n,w,flip(pts)) for n,w,pts in tracks]
body=[Polygon(flip(g.exterior.coords)) for g in body]
for j,y in [(9,9.3),(10,-9.3)]:
 pads.append(('J1',j,'MP'+str(j),[(32.625+u,y+v) for u,v in [(-1.6,-.4),(1.6,-.4),(1.6,.4),(-1.6,.4)]]))
def checks():
 nets={}
 for d,num,n,pts in pads:nets.setdefault(n,[]).append(Polygon(pts))
 for n,w,pts in tracks:nets[n].append(LineString(pts).buffer(w/2))
 ns={n:unary_union(v) for n,v in nets.items()}
 print('broken',[(n,v.geom_type) for n,v in ns.items() if v.geom_type!='Polygon'])
 cl=sorted((ns[n].distance(ns[k]),n,k) for n in ns for k in ns if n<k)
 for gap,n,k in cl[:12]:
  from shapely.ops import nearest_points
  print(round(gap,4),n,k,tuple(round(q,3) for q in nearest_points(ns[n],ns[k])[0].coords[0]))
 print('holes',min(n.distance(Point(h))-1.4 for h in holes for n in ns.values()))
 print('edge',min(35-max(x for x,y in n.convex_hull.exterior.coords) for n in ns.values()))
 print('body',min(p.distance(q) for j,p in enumerate(body) for q in body[:j]))
 return ns,cl
if __name__=='__main__':checks()






