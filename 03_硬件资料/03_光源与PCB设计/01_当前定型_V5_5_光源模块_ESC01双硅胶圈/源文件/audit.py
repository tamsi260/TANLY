"""Read-only V5.5 epro2 verification. Outputs are separate from source design."""
from pathlib import Path
import json,zipfile,csv,collections,math,sys
from hashlib import sha256
sys.path.insert(0,str(Path.home()/'AppData/Local/Temp/v5sh'))
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate,translate
from shapely.ops import unary_union
root=Path(__file__).resolve().parent.parent
f=root/'V5_5_3535_ESC01.epro2'
report=[f.name,sha256(f.read_bytes()).hexdigest()]
fp={};boards={}
with zipfile.ZipFile(f) as z:
 assert z.testzip() is None
 for row in z.read(next(i for i in z.namelist() if i.endswith('.epru'))).decode().splitlines():
  if not row:continue
  h,b=map(json.loads,row[:-1].split('||',1));k=h['type']
  if k=='DOCHEAD':
   doc=collections.defaultdict(list)
   if b['docType']=='FOOTPRINT':fp[b['uuid']]=doc
   if b['docType']=='PCB':boards[b['uuid']]=doc
  doc[k].append((h.get('id'),b))
def mm(x):return .0254*x
def coord(x):return mm(x-2000)
def pt(b):return (coord(b['centerX']),coord(b['centerY']))
def polygon(p,fn):
 a=[fn(x) for x in p if x!='L']
 return Polygon(zip(a[::2],a[1::2]))
def disk(x,y,r):return Point(x,y).buffer(r,64)
assert len(boards)==2
pins={};places=[];preview=[]
for uid,d in boards.items():
 n=int(d['META'][0][1]['title'][3])
 board=polygon(d['POLY'][0][1]['path'],coord)
 if n==3:
  typ,x,y,r=d['POLY'][1][1]['path'];assert typ=='CIRCLE'
  board=board.difference(disk(coord(x),coord(y),mm(r)))
 copper=[];holes=[]
 for _,b in d['PAD']:
  if b['hole']:
   assert not b['plated']
   holes.append(disk(*pt(b),mm(b['hole']['width'])/2))
  else:copper.append((b['num'],1,disk(*pt(b),mm(b['defaultPad']['width'])/2),'fid'))
 assert len(holes)==4
 board=board.difference(unary_union(holes))
 nets={tuple(json.loads(k)[1:3]):b['padNet'] for k,b in d['PAD_NET']}
 for cid,c in d['COMPONENT']:
  attr={b['key']:b['value'] for _,b in d['ATTR'] if b['parentId']==cid}
  ref=attr['Designator'];x,y,t=coord(c['x']),coord(c['y']),c['angle']
  places.append([n,ref,attr['Name'],round(x,4),round(y,4),t])
  for _,b in fp[attr['Footprint']]['PAD']:
   sh=b['defaultPad'];num=b['num'];net=nets[cid,num]
   if sh['padType']=='RECT':
    u,v=mm(b['centerX']),mm(b['centerY']);w,h=mm(sh['width'])/2,mm(sh['height'])/2
    g=box(u-w,v-h,u+w,v+h)
   else:g=polygon(sh['path'],mm)
   assert g.is_valid
   g=translate(rotate(g,t,origin=(0,0)),x,y)
   pins[n,ref,int(num)]=(net,g.centroid.x,g.centroid.y)
   copper.append((net,1,g,ref+'.'+num))
 for _,b in d['LINE']:
  g=LineString([(coord(b[k+'X']),coord(b[k+'Y'])) for k in ('start','end')]).buffer(mm(b['width'])/2)
  copper.append((b['netName'],b['layerId'],g,'track'))
 for _,b in d['VIA']:
  copper.append((b['netName'],0,disk(*pt(b),mm(b['viaDiameter'])/2),'via'))
 if n==1:
  assert all(l==1 for _,l,*_ in copper)
  assert any(b['material']=='Aluminum' for _,b in d['LAYER_PHYS'])
 grouped=collections.defaultdict(list)
 for net,l,g,a in copper:grouped[net,l].append(g)
 merged=[(net,l,unary_union(v)) for (net,l),v in grouped.items()]
 clearance=min((g.distance(h),a,b) for j,(a,l,g) in enumerate(merged) for b,k,h in merged[:j] if a!=b and (l==k or l*k==0))
 assert all(board.covers(g) for _,_,g in merged)
 edge=min((g.distance(board.boundary),a) for a,l,g in merged)
 report.append(f'PCB{n} {uid}   {board.bounds}   net area {board.area:.2f} mm2   vias {len(d["VIA"])}   min clearance {clearance}   edge incl NPTH {edge}')
 assert clearance[0]>=.197 and edge[0]>.30, report[-1]
 for net in set(a for a,l in grouped):
  parts=[(k,h) for a,k,g in merged if a==net for h in getattr(g,'geoms',[g])]
  reached=[parts.pop()]
  for k,g in reached:
   for l,h in parts[:]:
    if (k==l or k*l==0) and g.intersects(h):
     reached.append((l,h));parts.remove((l,h))
  assert not parts,(net,len(parts))
 preview.append((n,board,copper,holes))
paths=[];led={}
for j in ['JA','JB']:
 for i in range(1,15):
  a,x,y=pins[1,j,i];b,u,v=pins[3,j,15-i]
  assert abs(x-u)<.001 and y*v<0 and abs(abs(y)-20.45)<.001 and abs(abs(v)-20.45)<.001
  ref,pol=a.split('_');assert pins[1,ref,1 if pol=='K' else 2][0]==a
  led[ref,pol]=b
  paths.append([j,i,15-i,round(x,2),a,b])
assert len(led)==28 and pins[3,'J1',1][0]=='V_COM'
for i in range(1,8):
 mid=f'CH{i}_MID';end=f'CH{i}_N'
 a,b=sorted([f'D{2*i-1}',f'D{2*i}'],key=lambda k:led[k,'A']!='V_COM')
 assert [led[a,'A'],led[a,'K'],led[b,'A'],led[b,'K'],pins[3,'J1',i+1][0]]==['V_COM',mid,mid,end,end]
 report.append(f'CH{i}   J1.1 -> {a} -> {b} -> J1.{i+1}')
for name,rows in [('端子测量表',[['端子','PCB1针','PCB3针','装配X_mm','灯珠端','转接网络']]+paths),('贴片位置',[['PCB','位号','封装','X_mm','Y_mm','角度_deg']]+places)]:
 with (root/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as o:csv.writer(o).writerows(rows)
report.append('PASS   independent file geometry and connectivity only. Not native DRC.')
(root/'工程回读检查.txt').write_text('\n'.join(report),encoding='utf8')
print('\n'.join(report))

from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(2160,1000),'#f3f6fa')
pen=ImageDraw.Draw(im)
def title(x,y,text,size,color='#142e40'):
 pen.text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=color)
title(50,30,'V5.5    /    七色光源双板布线',42)
title(1430,51,'按 EPRO2 回读绘制    ·    同一坐标系俯视',26)
for ix,(n,layer) in enumerate([(1,1),(3,1),(3,2)]):
 _,board,copper,holes=next(r for r in preview if r[0]==n)
 cx=360+ix*710-(38 if n==3 else 0)
 def draw(g,col):
  def coords(r):return [(round(cx+12*x),round(526-12*y)) for x,y in r.coords]
  pen.polygon(coords(g.exterior),fill=col)
  for r in g.interiors:pen.polygon(coords(r),fill='#f3f6fa')
 draw(board,'#163b47')
 for net,l,g,tag in copper:
  if l in (0,layer):
   draw(g,('#f5c96e' if tag!='track' else ('#55d2c3' if layer==1 else '#98baff')))
   if l==0:draw(g.centroid.buffer(.155),'#18212c')
 title(50+ix*710,133,['PCB1   铝基板 · 顶层','PCB3   转接板 · 顶层','PCB3   转接板 · 底层'][ix],29)
 title(50+ix*710,873,['39 × 48.9 mm   /   0 过孔','52 × 48.9 mm   /   44 过孔','底层按顶视方向显示，未镜像'][ix],25)
title(50,939,'仅供布线核对    /    不含阻焊、丝印、钢网及装配公差',22,'#45667a')
im.resize((1620,750),Image.Resampling.LANCZOS).save(root/'双板回读.png')

