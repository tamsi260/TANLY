import pymupdf as fitz
d=fitz.open("l1cu.pdf")
p=d[26]
pix=p.get_pixmap(dpi=220); pix.save("l1cu_p27.png"); print(pix.width,pix.height)
