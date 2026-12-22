from cad import *
text=(next(out.parent.glob('09_V4D*'))/'iso.py').read_text(encoding='utf-8-sig')
text=text[text.index('from OCP.BRepMesh'):].replace('if section and j==2:continue','if section and j in [2,9,10]:continue').replace('if section and j>=10 and leds[j-10][5]>0:continue','if section and j>=10 and (not name.startswith("D") or float(next(l for l in leds if l[0]==name)[4])>0):continue').replace("('496467' if j==9 else 'f0a339')","('167065' if j==9 else ('f0a339' if name.startswith('D') else ('345477' if name.startswith('loom') else 'a0a8b3')))").replace('q*16','q*12').replace('batch-[0,0,25]','batch-[0,0,31]').replace('散热盖与金属装配台','V5  环形转接板与线束包络').replace('V4D     /','V5     /').replace('V4D_','V5_').replace("view(False,-45,22)","view(False,-43,32)")
exec(text)
