import pymupdf as fitz
d=fitz.open("l1cu.pdf")
for n in (2,29):
    p=d[n-1]
    pix=p.get_pixmap(dpi=150)
    pix.save(f"l1cu_p{n}.png")
    print(n, pix.width, pix.height)
