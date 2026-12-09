import urllib.request, ssl, pymupdf as fitz
url="https://docs.rs-online.com/0889/0900766b81437e6e.pdf"
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
data=urllib.request.urlopen(req, timeout=90, context=ctx).read()
open("l1c1.pdf","wb").write(data); print("bytes", len(data))
d=fitz.open("l1c1.pdf"); print("pages", d.page_count)
for i,p in enumerate(d):
    t=p.get_text(); low=t.lower()
    if "solder pad" in low or "mechanical dimension" in low:
        print("p", i+1, [k for k in ["solder pad","mechanical dimension"] if k in low])
