import fitz
d=fitz.open("l1cu.pdf")
print("pages",d.page_count)
hits=[]
for i,p in enumerate(d):
    t=p.get_text()
    low=t.lower()
    if ("anode" in low and "cathode" in low) or "pad 1" in low or "pin 1" in low:
        hits.append(i)
print("hits",hits)
for i in hits[:6]:
    t=d[i].get_text()
    for ln in t.splitlines():
        if any(k in ln.lower() for k in ["anode","cathode","pad","pin"]):
            print(f"[p{i+1}] {ln.strip()[:140]}")
