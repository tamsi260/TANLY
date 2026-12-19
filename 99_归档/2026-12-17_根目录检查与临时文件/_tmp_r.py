import sys,re
sys.stdout.reconfigure(encoding="utf-8")
s=open("_tmp_b102.txt",encoding="utf-8").read()
for m in list(re.finditer("IDR",s)):
    i=m.start()
    print("=====",i)
    print(s[max(0,i-700):i+700].replace("\\n"," ")[:1400])
