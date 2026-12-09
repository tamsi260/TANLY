import re
t = open(r"E:\比赛\挑战杯\_tmp_epro2\pcb_section.txt", encoding="utf-8-sig", errors="replace").read()
for m in re.finditer(r'\{"type":"COMPONENT"[^\n]*', t):
    s = m.group(0)
    def g(k):
        mm = re.search(r'"%s":"([^"]*)"' % k, s)
        return mm.group(1) if mm else "?"
    print(g("designator"), "|", g("name"), "|", g("footprint"), "|", g("device"), "|", g("layer"))
