"""Export the single-copper board. All points in mm, component side, y up."""
from layout import *
import re,math
from shapely.geometry import box
fab=out/'CAM_review';fab.mkdir(exist_ok=True)
ns,gaps=checks()
assert gaps[0][0]>=.20 and all(s.geom_type=='Polygon' for s in ns.values())
edge=Point(0,0).buffer(28,quad_segs=512).intersection(box(-26,-30,30,30)).union(box(24,-11,35,11))
hole=unary_union([Point(h).buffer(1.4,quad_segs=128) for h in holes])
pins=[n for d,j,n,p in pads if d=='J1' and j<=8]
assert pins==[V]+[N(j) for j in range(1,8)]
def write(name,h,data):
 with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(h);w.writerows(data)
write('LED_选购.csv',['通道','位置','商家3535选项_nm','颜色','单颗Vf_V','两串Vf_V','标称最大_mA','安装数量','建议备料含样品','商品ID'],[[f'CH{i}',f'D{i*2-1}/D{i*2}',a,c,f'{lo:.1f}~{hi:.1f}',f'{lo*2:.1f}~{hi*2:.1f}','≤700',2,4,'1099795270382'] for i,(a,c,lo,hi) in enumerate(bands,1)])
write('接线表.csv',['J1由下至上','铜网','旧J1针号','灯板X','灯板Y'],[[i+1,n,1 if n==V else int(n[2])+1,x,round(y,2)] for i,(n,(x,y)) in enumerate(zip(pins,wires))])
write('LED_定位与极性.csv',['位号','通道','波段nm','中心X','中心Y','K朝向_从灯面正X逆时针角_非机贴旋转角','2_A','1_K'],[[d,ch,b,round(x,5),round(y,5),round(t%360,5),a,k] for d,ch,b,t,x,y,a,k in sorted(leds,key=lambda c:int(c[0][1:]))])
# Markings, strokes centered in the clear central disk and near wire pads
silk=[]
segs=[((0,2),(1,2)),((1,2),(1,1)),((1,1),(1,0)),((0,0),(1,0)),((0,1),(0,0)),((0,2),(0,1)),((0,1),(1,1))]
def digit(i,x,y,s=.74):
 for j in ['','12','01643','01623','5612','05623','056423','012'][i]:
  a,b=segs[int(j)];silk.append([(x+s*(u-.5),y+s*(v-1)) for u,v in [a,b]])
for d,ch,band,t,x,y,a,k in leds:
 digit(ch,*xy(9.1,t))
 silk.append([rot(18.55,-.60,t),rot(18.55,.60,t)])
for i,(x,y) in enumerate(wires):
 if i!=0:digit(channel(sorder[i]),23.77,y,.42)
 else:silk.extend([[(23.45,y),(24.09,y)],[(23.77,y-.35),(23.77,y+.35)]])
silk.extend([[(-1,0),(1,0)],[(0,-1),(0,1)]])
def cent(c):return c[4:6]
def kxy(x,y):return f'{100+x:.6f} {100-y:.6f}'
def fl(x):return f'{x:.6f}'
# KiCad front-only traces, no back pads or through connections. Logical B.Cu only in editor layer list.
netnames=list(ns);idx=lambda n:netnames.index(n)+1
a=['(kicad_pcb (version 20221018) (generator pcbnew)','(general (thickness 1.0)) (paper "A4")',
'(layers (0 "F.Cu" signal) (31 "B.Cu" signal) (37 "F.SilkS" user "F.Silkscreen") (39 "F.Mask" user) (44 "Edge.Cuts" user) (49 "F.Fab" user))','(setup (pad_to_mask_clearance 0.04))','(net 0 "")']
for n in netnames:a.append(f'(net {idx(n)} "{n}")')
for d,x,y in [(c[0],*cent(c)) for c in leds]+[('J1',29.5,0)]:
 a.append(f'(footprint "V4E:{("LED3535" if d!="J1" else "WAFER-PH2.0-8PWT-W1-P")}" (layer "F.Cu") (at {kxy(x,y)}) (attr smd) (fp_text reference "{d}" (at 0 0) (layer "F.SilkS") hide (effects (font (size 0.7 0.7)(thickness 0.12)))) (fp_text value "{d}" (at 0 0)(layer "F.Fab") hide (effects (font (size 0.7 0.7)(thickness 0.12))))')
 for ref,j,n,pts in pads:
  if ref!=d:continue
  pp=Polygon(pts);u,v=pp.centroid.coords[0];verts=' '.join(f'(xy {fl(g-u)} {fl(v-h)})' for g,h in pts)
  a.append(f'(pad "{j}" smd custom (at {fl(u-x)} {fl(y-v)}) (size 0.25 0.25) (layers "F.Cu" "F.Mask") (net {idx(n)} "{n}") (options (clearance outline) (anchor rect)) (primitives (gr_poly (pts {verts})(width 0)(fill yes))))')
 a.append(')')
for x,y in holes:
 a.append(f'(footprint "V4E:NPTH" (layer "F.Cu")(at {kxy(x,y)}) (attr exclude_from_pos_files exclude_from_bom) (pad "" np_thru_hole circle (at 0 0)(size 2.8 2.8)(drill 2.8)(layers "*.Cu" "*.Mask")))')
for n,w,pts in tracks:
 for p,q in zip(pts,pts[1:]):a.append(f'(segment(start {kxy(*p)})(end {kxy(*q)})(width {w})(layer "F.Cu")(net {idx(n)}))')
for p,q in silk:a.append(f'(gr_line (start {kxy(*p)})(end {kxy(*q)})(stroke(width 0.15)(type default))(layer "F.SilkS"))')
tmax=math.degrees(math.acos(-26/28))
cut=math.degrees(math.asin(11/28))
tab=[xy(28,-cut),(35,-11),(35,11),xy(28,cut)]
for pt,qt in zip(tab,tab[1:]):
 a.append(f'(gr_line (start {kxy(*pt)})(end {kxy(*qt)})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))')
for t,u in [(-tmax,-cut),(cut,tmax)]:
 a.append(f'(gr_arc (start {kxy(*xy(28,t))})(mid {kxy(*xy(28,(t+u)/2))})(end {kxy(*xy(28,u))})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))')
a.append(f'(gr_line (start {kxy(*xy(28,tmax))})(end {kxy(*xy(28,-tmax))})(stroke(width 0.05)(type default))(layer "Edge.Cuts"))')
layout='\n'.join(a+[')'])
assert layout.count('(')==layout.count(')')
(out/'V4E_SingleCu.kicad_pcb').write_text(layout,encoding='utf8')
def gc(x,y):return f'X{round((30+x)*1e6)}Y{round((30+y)*1e6)}'
def ger(ext,regions,lines):
 widths=sorted(set([.1]+[w for w,_ in lines]))
 a=['G04 V4E REVIEW ONLY - 1L Al PCB, component side*','%FSLAX46Y46*%','%MOMM*%','%LPD*%']+[f'%ADD{10+i}C,{w:.6f}*%' for i,w in enumerate(widths)]+['D10*','G01*']
 def draw(pts):
  for i,pt in enumerate(pts):a.append(gc(*pt)+('D02*' if i==0 else 'D01*'))
 for shape in regions:
  a.append('G36*');draw(shape.exterior.coords);a.append('G37*')
 for w,pts in lines:
  a.append(f'D{10+widths.index(w)}*');draw(pts)
 (fab/('V4E.'+ext)).write_text('\n'.join(a+['M02*','']),encoding='ascii')
lands=[Polygon(p) for _,_,_,p in pads]
masks=[x.buffer(.04,join_style=2) for x in lands]
ger('GTL',lands,[(w,p) for n,w,p in tracks])
ger('GTS',masks,[])
ger('GTO',[],[(.15,p) for p in silk])
ger('GKO',[],[(.05,edge.exterior.coords)])
(fab/'V4E-NPTH.drl').write_text('M48\n;FORMAT=3:3\nMETRIC,TZ\nT01C2.800\n%\nG90\nT01\n'+''.join(f'X{x+30:.3f}Y{y+30:.3f}\n' for x,y in holes)+'M30\n',encoding='ascii')
# Independent Gerber readback of the exported subset (regions, round draws)
def decode(ext):
 lines=(fab/('V4E.'+ext)).read_text().splitlines()
 dr={};reg=False;shapes=[]
 for line in lines:
  if line.startswith('%ADD'):dr[int(line[4:6])]=float(line.split(',')[1].split('*')[0])
  if line.startswith('D'):w=dr[int(line[1:-1])]
  if line=='G36*':reg=True;points=[]
  if line=='G37*':reg=False;shapes.append(Polygon(points))
  if line.startswith('X'):
   x,y,cmd=map(int,re.fullmatch(r'X(\d+)Y(\d+)D(\d+)\*',line).groups());p=(x/1e6-30,y/1e6-30)
   if reg:points.append(p)
   elif cmd==1:shapes.append(LineString([prev,p]).buffer(w/2))
   prev=p
 return unary_union(shapes)
cu=decode('GTL');ms=decode('GTS');ss=decode('GTO')
assert len(cu.geoms)==31 and len(ms.geoms)==52
assert not ss.intersects(ms)
assert edge.covers(cu) and not cu.intersects(hole)
for poly in cu.geoms:
 n={n for ref,j,n,p in pads if poly.covers(Polygon(p).centroid)}
 assert len(n)==1
 net=n.pop()
 segments=[LineString([a,b]).buffer(w/2) for nn,w,pts in tracks if nn==net for a,b in zip(pts,pts[1:])]
 exact=unary_union(segments+[Polygon(p) for _,_,nn,p in pads if nn==net])
 assert poly.symmetric_difference(exact).area<.0002
 assert poly.hausdorff_distance(ns[net])<.001
for ch in range(1,8):
 k=str(ch)
 assert {(d,j) for d,j,n,_ in pads if n==M(ch)}=={('D'+str(2*ch-1),1),('D'+str(2*ch),2)}
 assert ('D'+str(2*ch-1),2) in [(d,j) for d,j,n,_ in pads if n==V]
 assert ('D'+str(2*ch),1) in [(d,j) for d,j,n,_ in pads if n==N(ch)]
 assert pins.count(N(ch))==1
dist=min(p.distance(q) for i,p in enumerate(cu.geoms) for q in list(cu.geoms)[:i])
report=f"""V4E / 单面铝基板 / Gerber 几何回读
铜层 1 (GTL)，背铜 0，电气过孔 0，跳线 0，机械孔 4 × Φ2.8 NPTH。
14 个 LED，PH2.0 卧贴 8 脚 + 2 个独立固定岛。15 个电气网络、14 个独立散热岛。铜连通区域 {len(cu.geoms)}，阻焊开窗 {len(ms.geoms)}。
7 路均已按共阳 → 奇数灯 → 偶数灯 → 独立回线校核。全部铜岛与预期网络几何相符。
最小线宽 {min(w for n,w,p in tracks):.3f} mm
异网最小铜间距 {dist:.4f} mm
铜到板边 {cu.distance(edge.boundary):.4f} mm
铜到孔边 {cu.distance(hole):.4f} mm
丝印到开窗 {ss.distance(ms):.4f} mm
最小灯体间距 {min(p.distance(q) for j,p in enumerate(body) for q in body[:j]):.4f} mm
未验证实物引脚、厂商钢网、热阻、蚀刻补偿、板厂工艺及实机表现。自编几何检查不取代 EDA 与板厂审查。
"""
print(report);(out/'布线检查.txt').write_text(report,encoding='utf8')
assert dist>=.20







