import pymupdf as fitz
d=fitz.open("l1c1.pdf")
for n in (21,23):
    p=d[n-1]; pix=p.get_pixmap(dpi=200); pix.save(f"l1c1_p{n}.png"); print(n, pix.width, pix.height)
