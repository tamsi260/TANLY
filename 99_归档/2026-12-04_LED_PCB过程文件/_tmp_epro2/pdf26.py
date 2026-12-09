import pymupdf as fitz
d=fitz.open("l1cu.pdf")
p=d[25]
pix=p.get_pixmap(dpi=200); pix.save("l1cu_p26.png"); print(pix.width,pix.height)
print(p.get_text()[:1200])
