import urllib.request, ssl
url="https://datasheet.octopart.com/L1CU-GRN1000000000-Philips-Lumileds-datasheet-133510416.pdf"
try:
    ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
    req=urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
    data=urllib.request.urlopen(req, timeout=60, context=ctx).read()
    open("l1cu.pdf","wb").write(data); print("ok", len(data))
except Exception as e:
    print("FAIL", type(e).__name__, e)
