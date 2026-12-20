import glob,zipfile
z=zipfile.ZipFile(glob.glob('03*/**/PCB1_2L*.zip',recursive=True)[0])
from pathlib import Path
import json,csv,re
folder=Path(z.filename).parent
def pcb(path):
 f=zipfile.ZipFile(path);s=f.read(next(k for k in f.namelist() if k.endswith('epru'))).decode()
 res=[]
 for doc in s.split('{"type":"DOCHEAD"')[1:]:
  if '"docType":"PCB"' not in doc.split('\n')[0]:continue
  D={}
  for l in doc.split('\n')[1:]:
   if not l:continue
   h,b=l[:-1].split('||',1);a=json.loads(h)
   if a['type'] in ['COMPONENT','PAD','PAD_NET','VIA','POLY','LINE','ATTR','POUR','POURED','STRING']:D[a['type'],a['id']]=json.loads(b)
  res.append(D)
 return res
src=pcb(glob.glob('03*/**/Pro*.epro2',recursive=True)[0]);dest=pcb(folder/'PCB1_MCPCB_2L.epro2')
for a,b in zip(src,dest):
 print(len(a),len(b),len(a.keys()-b.keys()),[k for k,v in a.items() if b.get(k)!=v][:4])
assert src[1]==dest[1] and all(dest[0][k]==v for k,v in src[0].items())
tp=sorted((v['num'],v['netName'],v['centerX'],v['centerY']) for (t,i),v in dest[0].items() if t=='PAD' and v['num'].startswith('T'))
assert len(tp)==18
with open(folder/'测点坐标.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['编号','网络','圆心相对X_mm','圆心相对Y_mm'])
 for id,n,x,y in tp:w.writerow([id,n,round((x-2000)*.0254,5),round((y-2000)*.0254,5)])
def flashes(ext):
 a=z.read(next(k for k in z.namelist() if k.endswith(ext))).decode()
 return [(int(x),int(y)) for x,y in re.findall('X([0-9]+)Y([0-9]+)D03',a)]
for id,n,x,y in tp:
 for ext in ['GTS','GTL','GTP']:
  assert any(abs(x*2540-u)<3 and abs(y*2540-v)<3 for u,v in flashes(ext))==(ext!='GTP')
notes="""PCB1 | 45 mm 七色 LED 灯板 | 同侧双层铝基板 DFM 评审稿
仅供工艺确认及报价。待板厂回签叠层和钻孔图后再投产。

1. 由元件面向下依次为白色阻焊与黑色丝印、L1、层间介质、L2、导热绝缘层、铝基底。双层铜均在铝板同侧。仅顶面装配。背面铝板用于贴合散热件。建议按每层 1 oz、总厚 1.6 mm、导热绝缘层 3 W/(m·K) 报价，实际总厚与热阻待确认。
2. 工程沿用双铜层电气模型，默认 FR4 和 Bottom Layer 标签不代表成品叠层。GTL 对应 L1，GBL 对应埋在铝基底上方的 L2，L2 含 TH_PAD 铺铜。不得将 L2 做到铝板背面。无需背面阻焊、背面丝印。
3. L1-L2 文件为 115 个直径 0.3048 mm 的金属化层间互连，仅连接两铜层，须与铝基底绝缘。建议先完成双层线路子板金属化再绝缘压合到铝板。不得贯穿铝板。请确认最小孔环、填孔、绝缘耐压及热阻。原生 Gerber 中两个 PTH 文件重复，评审包仅保留一份。
4. NPTH 为 4 个直径约 2.70 mm 的整板贯穿安装孔。板框、安装孔、LED 和接口焊盘位置固定，任何位移须先确认。T01 至 T18 为顶层测试点，铜盘直径 1.2192 mm，开窗 1.3208 mm，不开钢网。T18 为 TH_PAD，禁止默认接铝底或电源地。
5. 请回传叠层、孔表、最小间距和 DFM 结果。EDA 电气检查通过不涵盖铝基加工、光学装配净空及满载温升。"""
(folder/'铝基加工说明.txt').write_text(notes,encoding='utf-8-sig')
drill=lambda k:[l for l in z.read(k).splitlines() if l.startswith(b'X')]
assert drill('Drill_PTH_Through.DRL')==drill('Drill_PTH_Through_Via.DRL') and len(drill('Drill_PTH_Through.DRL'))==115 and len(drill('Drill_NPTH_Through.DRL'))==4
with zipfile.ZipFile(folder/'PCB1_MCPCB_2L_仅供DFM.zip','w',zipfile.ZIP_DEFLATED) as out:
 out.write(folder/'铝基加工说明.txt','00_铝基加工说明.txt')
 for k in z.namelist():
  if k.endswith(('GTL','GBL','GTO','GTS','GTP','GKO','NPTH_Through.DRL','_Via.DRL')):
   out.writestr('Drill_L1-L2_ONLY.DRL' if k.endswith('_Via.DRL') else k,z.read(k))
print('verified')

with zipfile.ZipFile(folder/'PCB1_MCPCB_2L.epro2') as f,zipfile.ZipFile(folder/'LED_2L_验证版.epro2','w',zipfile.ZIP_DEFLATED) as o:
 for k in f.namelist():
  data=f.read(k)
  if k.endswith('.epru'):k='LED_2L_验证版.epru'
  if k=='project2.json':data=json.dumps(dict(json.loads(data),title='LED_2L_验证版'),ensure_ascii=False).encode()
  o.writestr(k,data)
