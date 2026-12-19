import urllib.request,json,zipfile,io,os,sys
sys.stdout.reconfigure(encoding="utf-8")
j=json.load(urllib.request.urlopen("https://pypi.org/pypi/xlrd/json",timeout=30))
vers=j["releases"]
url=None
for v in sorted(vers,key=lambda s:[int(x) for x in s.split(".") if x.isdigit()])[::-1]:
    for f in vers[v]:
        if f["filename"].endswith(".whl"):
            url=(v,f["url"],f["filename"]); break
    if url: break
print("picked",url[0],url[2])
data=urllib.request.urlopen(url[1],timeout=60).read()
d="E:\\比赛\\挑战杯\\_tmp_chk\\xldeps"; os.makedirs(d,exist_ok=True)
zipfile.ZipFile(io.BytesIO(data)).extractall(d)
print("extracted",len(os.listdir(d)))
