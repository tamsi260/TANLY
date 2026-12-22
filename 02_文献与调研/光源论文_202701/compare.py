from pathlib import Path
import numpy as np,csv
p=Path(__file__).parent/'API_run'
for d in (8,9):
 arr=[np.loadtxt(p/f'{n}D{d}.csv',delimiter=',') for n in ['pol','check','energy']]
 print(d,np.mean([x.sum() for x in arr])*1000,np.std([x.sum() for x in arr],ddof=1)*1000)
 np.savetxt(p/f'meanD{d}.csv',np.mean(arr,axis=0),delimiter=',')
with (p/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['case','square_mm','bin_mm','fraction','CV_pct','min_mean_pct'])
 for name in ['K0','K','meanD9','matchedD9']:
  file=p/(name+'.csv')
  if not file.exists():continue
  a=np.loadtxt(file,delimiter=',');assert a.shape==(80,80) and a.sum()>0
  print(name,a.sum())
  for k,b in [(10,2),(15,3),(20,4),(15,5)]:
   q=a[40-k:40+k,40-k:40+k].reshape(2*k//b,b,2*k//b,b).sum((1,3))
   row=[name,k/5,b/10,q.sum()/a.sum(),100*q.std()/q.mean(),100*q.min()/q.mean()]
   print(*[round(float(v),4) for v in row[1:]])
   w.writerow(row)
   y,x=np.indices(q.shape)+.5-len(q)/2
   v=q[x*x+y*y<=(len(q)/2)**2]
   w.writerow([name+'_circle',k/5,b/10,v.sum()/a.sum(),100*v.std()/v.mean(),100*v.min()/v.mean()])
   if k==15 and b==3:print('circle',v.std()/v.mean()*100)

