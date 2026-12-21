from pathlib import Path
import sys,math,json,zipfile,csv
temp=Path('C:/Users/mm/AppData/Local/Temp')
sys.path[:0]=[str(temp/'v5sh'),str(temp/'tb_cad_fast1220')]
import shapely as sh
from shapely.geometry import Polygon,Point,LineString,box
from math import *
root=Path('..');v4=next(root.glob('10_*'))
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
print(next(b for f in docs('FOOTPRINT') for a,b in rows(f,'PAD') if b['defaultPad']['padType']=='POLYGON'))
print(rows(d,'PAD')[0]);print([a['type'] for a,b in docs('FOOTPRINT')[0]][-22:]);print(rows(d,'ATTR')[-1]);print([l[:130] for a,l in docs('CONFIG')[0]][:3])
