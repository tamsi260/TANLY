# -*- coding: utf-8 -*-
import json, math, sys
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
D = json.load(open(r'E:\比赛\挑战杯\.tmp_pcb_data.json', encoding='utf-8-sig'))
x0, x1, y0, y1 = 1180, 2420, 1350, 2250
S = 4.0
W = int((x1-x0)*S); H = int((y1-y0)*S)
img = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(img, 'RGBA')
try:
    font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 15)
    fontb = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 16)
except Exception:
    font = ImageFont.load_default(); fontb = font
def tx(x): return (x-x0)*S
def ty(y): return (y1-y)*S
# grid
for gx in range(int(x0//50*50), int(x1)+1, 50):
    c = (200,200,200,90) if gx % 100 == 0 else (230,230,230,90)
    d.line([(tx(gx),0),(tx(gx),H)], fill=c, width=1)
    if gx % 100 == 0:
        d.text((tx(gx)+2, 2), str(gx), fill=(90,90,90), font=font)
for gy in range(int(y0//50*50), int(y1)+1, 50):
    c = (200,200,200,90) if gy % 100 == 0 else (230,230,230,90)
    d.line([(0,ty(gy)),(W,ty(gy))], fill=c, width=1)
    if gy % 100 == 0:
        d.text((2, ty(gy)+1), str(gy), fill=(90,90,90), font=font)

def pad_rect(p):
    px, py = p['x'], p['y']; rot = math.radians(p.get('rot', 0) or 0)
    sh = p['pad']; typ = sh[0]
    if typ == 'POLYGON':
        nums = [v for v in sh[1] if isinstance(v, (int, float))]
        return [(ptx, pty) for ptx, pty in zip(nums[0::2], nums[1::2])]
    w = float(sh[1]); h = float(sh[2])
    c, s = math.cos(rot), math.sin(rot)
    if typ == 'ELLIPSE':
        # approximate with 24-gon
        pts = []
        for k in range(24):
            a = 2*math.pi*k/24
            ex, ey = w/2*math.cos(a), h/2*math.sin(a)
            pts.append((px+ex*c-ey*s, py+ex*s+ey*c))
        return pts
    corners = [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    return [(px+ux*c-uy*s, py+ux*s+uy*c) for ux,uy in corners]

def inreg(x,y): return x0-30<=x<=x1+30 and y0-30<=y<=y1+30
# lines
for l in D['lines']:
    if not (inreg(l['x1'],l['y1']) or inreg(l['x2'],l['y2'])): continue
    color = (230,0,0,230) if l['layer']==1 else (0,0,230,230)
    d.line([(tx(l['x1']),ty(l['y1'])),(tx(l['x2']),ty(l['y2']))], fill=color, width=3)
# pads
for p in D['pads']:
    if not inreg(p['x'],p['y']): continue
    pts = pad_rect(p)
    layer = p['layer']
    if layer == 12: fill=(150,150,150,210)
    elif layer == 1: fill=(240,140,40,210)
    else: fill=(150,100,220,210)
    if p['net'] == '3V3': fill=(0,180,0,220)
    if p['net'] == 'MUX_S0': fill=(0,120,255,220)
    if p['net'] == '': fill=(140,140,140,180)
    d.polygon([(tx(x),ty(y)) for x,y in pts], fill=fill, outline=(40,40,40,255))
    label = f"{p['num']}"
    if p['net']: label += f" {p['net']}"
    d.text((tx(p['x'])+3, ty(p['y'])-8), label, fill=(0,0,0,255), font=font)
# vias
for v in D['vias']:
    if not inreg(v['x'],v['y']): continue
    r = v['d']/2
    d.ellipse([tx(v['x']-r),ty(v['y']+r),tx(v['x']+r),ty(v['y']-r)], fill=(0,150,0,230), outline=(0,0,0,255))
    d.text((tx(v['x'])+8, ty(v['y'])-8), f"via {v['net']}", fill=(0,80,0,255), font=font)
# comps designators
for c in D['comps']:
    if inreg(c['x'],c['y']):
        d.text((tx(c['x'])-10, ty(c['y'])-10), c['des'], fill=(0,0,0,255), font=fontb)
img.save(r'E:\比赛\挑战杯\.tmp_route_zoom.png')
print('saved', W, H)
