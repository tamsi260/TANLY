from pathlib import Path
out=Path.cwd()
exec(next((Path(__file__).resolve().parent.parent.parent / '99_历史方案归档_V1至V4E_勿下单').glob('09_V4D*/ray.py')).read_text(encoding='utf-8-sig').split("if __name__")[0].replace('from layout import out',''))
with open('光学对照.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['方案','腔壁反射率','板面反射率','射线数','直达%','过喉口%','15度内%','壁损%','板损%','余量%'])
 for r,R,h in [(16.2,19,15.95),(12.5,19,15.95),(12.5,15.3,15.95),(12.5,15.3,13.95),(12,14.8,13.95)]:
  for b in [.78,.92]:
   v=run(f'r{r}_cup{R}_H{h}',h,h-7,3,R,r,1,.95,b);w.writerow(v);print(v,flush=True)
