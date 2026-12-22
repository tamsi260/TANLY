from pathlib import Path
import sys,math,json,zipfile,csv
temp=Path('C:/Users/mm/AppData/Local/Temp')
sys.path[:0]=[str(temp/'v5sh'),str(temp/'tb_cad_fast1220')]
import shapely as sh
from shapely.geometry import Polygon,Point,LineString,box
from math import *
root=Path('..');v4=next(root.glob('10_*'))
R=12.5
def xy(r,t):return r*cos(radians(t)),r*sin(radians(t))
holes=[xy(20.35,t) for t in [45,135,225,315]]
leds=list(csv.reader(open(v4/'LED_定位与极性.csv',encoding='utf-8-sig')))[1:]
leds.sort(key=lambda l:float(l[5])%360)
def rect(w,h):return [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
def rotate(p,t):
 x,y=p;a,b=xy(1,t);return a*x-b*y,a*y+b*x
def board(n):
 p=Point(0,0).buffer(22.5,quad_segs=64).intersection(box(-26,-29,29,29))
 for sign in (1,-1):
  x,w=0,9.5
  p=p.union(box(x-w,sign*19,x+w,sign*26))
 if n==3:p=p.union(box(18,-11,29.5,11))
 return p
ledshape=[(.925,-1.7),(1.65,-1.7),(1.65,-.5),(1.825,-.5),(1.825,.5),(1.65,.5),(1.65,1.7),(.925,1.7)]
thermal=[(-.55,-1.85),(-.3,-1.85),(-.3,-2.3),(.3,-2.3),(.3,-1.85),(.55,-1.85),(.55,1.85),(.3,1.85),(.3,2.3),(-.3,2.3),(-.3,1.85),(-.55,1.85)]
def make(n):
 components=[];copper=[];routes=[];pins=[];tp=[];silk=[];via=[]
 def part(ref,kind,x,y,t,arr):
  components.append((ref,kind,x,y,t,arr))
  for j,(a,b,poly,net) in enumerate(arr):
   g=Polygon([(x+u,y+v) for u,v in [rotate((a+u,b+v),t) for u,v in poly]])
   copper.append((net,g,1,ref+'_'+str(j+1)))
 def wire(net,w,L,layer=1):
  routes.append((net,w,L,layer));copper.append((net,LineString(L).buffer(w/2),layer,'wire'))
 if n==1:
  for i,l in enumerate(leds):
   d=l[0];t=i*180/7
   part(d,'LED3535',*xy(R,t),t,[(0,0,ledshape,d+'_K'),(0,0,[(-x,y) for x,y in ledshape],d+'_A'),(0,0,thermal,'TH_'+d)])
   silk.append((d,*xy(R-3.3,t)))
 for sign,J in [(1,'JA'),(-1,'JB')]:
  a=[];A=sign==1;count=14;off=0;S=sign if n==1 else -sign
  for k in range(count):
   i=k//2+(0 if A else 7)
   l=leds[i];d=l[0];pol='KA'[k%2]
   net=d+'_'+pol if n==1 else (('V_COM' if pol=='A' else 'CH'+l[1]+'_MID') if A else 'CH'+l[1]+('_MID' if pol=='A' else '_N'))
   x=off+sign*((count-1)/2-k);y=S*20.55
   if n==3:x=(int(l[1])-7.5 if net.endswith('MID') else int(l[1])-.5)
   pin=round((count+1)/2-S*(x-off))
   a.append(((count+1)/2-pin,0,rect(.6,1.55),net))
   pins.append((J,pin,d,pol,net,x,y))
   if n==1:
    t=(i%7)*180/7;u=t+(180/14 if pol=='A' else 0)
    r=14.8+.53*(6-k if k<7 else k-7)
    L=[(R+1.25,0)] if pol=='K' else [(R-1.3,0),(R-1.3,(R-1.3)*tan(radians(180/14)))]
    end=degrees(acos(x*sign/r))
    L=[rotate(p,t) for p in L]+[xy(r,u+(end-u)*j/32) for j in range(33)]+[(x*sign,20.55)]
    wire(net,.29,[(sign*X,sign*Y) for X,Y in L])
   else:
    Y=S*18.8;wire(net,.4 if net=='V_COM' else .32,[(x,y),(x,Y)])
    tp.append((net,x,Y,'T%02d'%((0 if A else 14)+pin)))
    copper.append((net,Point(x,Y).buffer(.35),1,'tp'))
  span=(count-1)/2+1.3
  a=sorted(a,key=lambda item:-item[0])+[(x,3.875,rect(1.2,1.8),J+'_MP'+str(j)) for j,x in enumerate([-span,span])]
  part(J,'SM%02dB-SRSS-TB'%count,off,S*20.55,0 if S==1 else 180,a)
  silk.extend([(J,off-span-1,18*S),('1',off+span*S,20*S)])
 if n==3:
  part('J1','PH2-8P',20.875,0,0,[(0,-7+2*i,rect(3,.9),'CH%d_N'%i if i else 'V_COM') for i in range(8)]+[(6.25,y,rect(3.2,.8),'MP'+str(j)) for j,y in enumerate([9.3,-9.3])])
  silk+=[('1',23.6,-7),('J1',24,0)]
  for j in range(7):
   X=j-6.5;r=17.25-.6*j;t=degrees(acos(X/r))
   wire('CH%d_MID'%(j+1),.34,[(X,18.8)]+[xy(r,t+(360-2*t)*k/72) for k in range(73)]+[(X,-18.8)])
   X=j+.5
   r=13.65+j*.6;a=degrees(acos(X/r));b=degrees(asin((2*j-5)/r))
   wire('CH%d_N'%(j+1),.34,[(X,18.8)]+[xy(r,a+(b-a)*k/40) for k in range(41)]+[(20.875,2*j-5)])
  for j in range(7):wire('V_COM',.38,[(j+.5,-18.8),(j+.5,-17.65)])
  wire('V_COM',.78,[(.5,-17.65),(6.5,-17.65)])
  a=-degrees(acos(6.5/16));b=-degrees(asin(7/16))
  wire('V_COM',.78,[(6.5,-17.65)]+[xy(16,a+(b-a)*k/36) for k in range(37)]+[(20.875,-7)])
 return components,copper,routes,pins,tp,silk,via,wire
def errors(c):
 results=[]
 for j,(n,g,k,s) in enumerate(c):
  for m,h,l,u in c[:j]:
   if m!=n and (l==k or not l*k) and g.distance(h)<.197: results.append((n,m,s,u,round(g.distance(h),3)))
 return results
if __name__=='__main__':
 c=make(1)[1];print(len(errors(c)),errors(c)[:14]);print(leds[0]);print(min(g.distance(Point(x,y))-1.4 for _,g,_,_ in c for x,y in holes))
def full(n):
 C,c,r,p,tp,s,v,wire=make(n)
 print(n,'shorts',errors(c)[:6],len(v))
 for net in set(m for m,*_ in c):
  parts=[(g,k) for m,g,k,u in c if m==net];S=[parts.pop()]
  for g,k in S:
   for h,l in parts[:]:
    if (k==l or k*l==0) and g.intersects(h):S.append((h,l));parts.remove((h,l))
  assert not parts,net
 return C,c,r,p,tp,s,v

