from layout import *
import uuid
z=zipfile.ZipFile(next(root.glob('02_*/Pro*.epro2')))
s=z.read(next(k for k in z.namelist() if k.endswith('epru'))).decode()
D=[]
for l in s.splitlines():
 if not l.startswith('{"type"'):continue
 a,b=l[:-1].split('||',1);a=json.loads(a)
 if a['type']=='DOCHEAD':d=[];D.append(d)
 d.append((a,b))
def docs(t):return [d for d in D if json.loads(d[0][1])['docType']==t]
def rows(d,t):return [(a,json.loads(b or '{}')) for a,b in d if a['type']==t]
d=docs('PCB')[0]

def uid():return uuid.uuid4().hex[:16]
def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def mil(x):return round(x/.0254,4)
def pos(x):return round(2000+x/.0254,4)
def path(P,F=pos):
 a=[F(t) for p in P for t in p];return a[:2]+['L']+a[2:]
def proto(t):return rows(d,t)[0][1]
def rec(a,b):return dump(a)+'||'+(b if isinstance(b,str) else dump(b))+'|'
docsout=[];fps={};ids={}
def begin(t,id,title,**kw):
 global lines,head,ticket
 head=dict(json.loads(d[0][1]),docType=t,uuid=id)
 ticket=12072;lines=[]
 if t in ['PCB','FOOTPRINT']:
  for a,b in (d if t=='PCB' else docs(t)[0]):
   if a['type'] in ['LAYER','PRIMITIVE','CANVAS','ACTIVE_LAYER','RULE_TEMPLATE','RULE','LAYER_PHYS','SILK_OPTS','PREFERENCE','PANELIZE']:
    lines.append(rec(a,b))
 add('META',dict(title=title,**kw),'META')
def add(t,b,id=None):
 global ticket
 ticket+=1;lines.append(rec(dict(type=t,ticket=ticket,id=id or uid()),b))
def end():
 docsout.append('\n'.join([rec(dict(type='DOCHEAD',ticket=ticket+1),head)]+lines))
A={n:full(n) for n in [1,3]}
for n,(C,*_) in A.items():
 for ref,kind,x,y,t,arr in C:
  if kind in fps:continue
  fps[kind]=uid();begin('FOOTPRINT',fps[kind],kind,description='V5',tags=[],source='')
  for j,(u,v,poly,net) in enumerate(arr,1):
   P=Polygon(poly);x0,y0,x1,y1=P.bounds
   if len(poly)==4:shape=dict(padType='RECT',width=mil(x1-x0),height=mil(y1-y0),radius=0)
   else:shape=dict(padType='POLYGON',path=path(poly+[poly[0]],mil))
   add('PAD',dict(proto('PAD'),num=str(j),layerId=1,hole=None,plated=True,centerX=mil(u+(x0+x1)/2),centerY=mil(v+(y0+y1)/2),defaultPad=shape,topSolderExpansion=mil(.04),topPasteExpansion=0),'e'+str(j))
  end()
for n,(C,c,r,p,tp,silk,V) in A.items():
 bid=uid();ids[n]=uid();begin('BOARD',bid,'Board'+str(n),zIndex=n);end()
 begin('PCB',ids[n],'PCB'+str(n),board=bid,parent='',source='',zIndex=n)
 for net in sorted(set(g[0] for g in c)):
  add('NET',proto('NET'),dump(['NET',net]));add('RULE_SELECTOR',{},dump(['RULE_SELECTOR',['NET',net]]))
 add('POLY',dict(proto('POLY'),path=path(board(n).exterior.coords),width=mil(.1)))
 if n==3:add('POLY',dict(proto('POLY'),path=['CIRCLE',2000,2000,mil(12.5)],width=mil(.1)))
 for j,(x,y) in enumerate(holes):
  add('PAD',dict(proto('PAD'),num='MH'+str(j+1),centerX=pos(x),centerY=pos(y),hole=dict(holeType='ROUND',width=mil(2.8),height=mil(2.8)),defaultPad=dict(padType='ELLIPSE',width=mil(2.8),height=mil(2.8))))
 for ref,kind,x,y,t,arr in C:
  cid=uid()
  add('COMPONENT',dict(proto('COMPONENT'),x=pos(x),y=pos(y),angle=round(t,6),attrs={'Unique ID':cid},pinSwapInfo={}),cid)
  for j,(_,_,_,net) in enumerate(arr,1):
   add('PAD_NET',dict(proto('PAD_NET'),padNet=net),dump(['PAD_NET',cid,str(j),'e'+str(j)]))
  for key,value in [('Footprint',fps[kind]),('Designator',ref),('Name',kind)]:
   add('ATTR',dict(proto('ATTR'),parentId=cid,key=key,value=value,x=pos(x),y=pos(y),angle=0,valueVisible=False))
 for net,w,L,layer in r:
  for (x,y),(X,Y) in zip(L,L[1:]):
   if hypot(X-x,Y-y)>.0001:add('LINE',dict(proto('LINE'),netName=net,startX=pos(x),startY=pos(y),endX=pos(X),endY=pos(Y),layerId=layer,width=mil(w)))
 for net,x,y in V:add('VIA',dict(proto('VIA'),netName=net,centerX=pos(x),centerY=pos(y),holeDiameter=mil(.3),viaDiameter=mil(.64)))
 for net,x,y,name in tp:add('PAD',dict(proto('PAD'),netName=net,num=name,centerX=pos(x),centerY=pos(y),layerId=1,plated=True,hole=None,defaultPad=dict(padType='ELLIPSE',width=mil(.7),height=mil(.7)),topPasteExpansion=-mil(.35),topSolderExpansion=mil(.04)))
 for label,x,y in silk+[('V5-'+str(n),-19.5,0)]:
  add('STRING',dict(proto('STRING'),text=label,x=pos(x-.27*len(label)),y=pos(y-.38),fontSize=mil(.76),strokeWidth=mil(.125)))
 end()
title='V5_2x14_R12p5'
with zipfile.ZipFile(title+'.epro2','w',zipfile.ZIP_DEFLATED) as f:
 f.writestr('project2.json',dump(dict(json.loads(z.read('project2.json')),title=title)))
 f.writestr(title+'.epru','\n'.join(docsout)+'\n')
json.dump(ids,open('ids.json','w'));print(ids)

