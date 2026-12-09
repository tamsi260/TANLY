import pymupdf as fitz
d=fitz.open("l1cu.pdf")
for i,p in enumerate(d):
    t=p.get_text()
    low=t.lower()
    for k in ["solder pad","recommended pcb","figure 14","footprint","mechanical dimension"]:
        if k in low:
            print(f"p{i+1}: {k}")
