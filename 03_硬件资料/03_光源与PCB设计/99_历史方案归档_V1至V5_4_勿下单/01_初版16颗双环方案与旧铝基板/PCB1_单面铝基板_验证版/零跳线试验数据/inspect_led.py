import glob,zipfile,json,collections
z=zipfile.ZipFile(glob.glob('../../Pro*.epro2',recursive=True)[0])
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
sys.path.insert(0,'.ledlibs')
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
json.dump(pads,open('led.json','w'))
pr=zipfile.ZipFile(glob.glob('../LED_PCB1*.epro2',recursive=True)[0])
tp=[]
for l in pr.read(next(p for p in pr.namelist() if p.endswith('.epru'))).decode().split('\n'):
 if l.startswith('{"type":"PAD",'):
  b=json.loads(l.split('||')[1][:-1])
  if b.get('num','').startswith(('J','T')) and b.get('defaultPad',{}).get('width')==34 and b.get('netName','') in [p[0] for p in pads]:tp.append([b['netName'],b['centerX']-2000,b['centerY']-2000,17,17,1,0,'TP',b['num']])
print(len(tp));assert len(tp)==56
json.dump(tp,open('tp.json','w'))


