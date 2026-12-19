# -*- coding: utf-8 -*-
import json, os, math
from PIL import Image, ImageDraw, ImageFont

D = r'E:\比赛\挑战杯\_chk_lr_pcb2'
epru = [f for f in os.listdir(D) if f.endswith('.epru')][0]
raw = open(os.path.join(D, epru), 'r', encoding='utf-8').read().splitlines()
docs = []
cur = None
for L in raw:
    if not L: continue
    i = L.find('||')
    if i < 0: continue
    h = json.loads(L[:i])
    ds = L[i+2:].rstrip()
    if ds.endswith('|'): ds = ds[:-1]
    try: d = json.loads(ds)
    except Exception: d = ds
    if h.get('type') == 'DOCHEAD':
        cur = {'head': dict(d, _h=h), 'recs': []}
        docs.append(cur)
    elif cur is not None:
        cur['recs'].append({'h': h, 'd': d})

pcb = [x for x in docs if x['head'].get('docType') == 'PCB' and x['head'].get('uuid') == '000e899bbf339f4e'][0]['recs']
fp_by = {x['head']['uuid']: x for x in docs if x['head'].get('docType') == 'FOOTPRINT'}

attrs = {}
for r in pcb:
    if r['h']['type'] == 'ATTR':
        attrs.setdefault(r['d']['parentId'], []).append(r['d'])
comps = []
for r in pcb:
    if r['h']['type'] == 'COMPONENT':
        at = attrs.get(r['h']['id'], [])
        des = ''
        fp = ''
        for a in at:
            if a.get('key') == 'Designator': des = a.get('value')
            if a.get('key') == 'Footprint': fp = a.get('value')
        comps.append({'id': r['h']['id'], 'x': r['d']['x'], 'y': r['d']['y'], 'angle': r['d'].get('angle', 0), 'des': des, 'fp': fp, 'layerId': r['d'].get('layerId', 1)})

padnet = {}
for r in pcb:
    if r['h']['type'] == 'PAD_NET':
        arr = json.loads(r['h']['id'])
        padnet[str(arr[1]) + '|' + str(arr[2]) + '|' + str(arr[3])] = r['d']['padNet']

# ---- coordinate transform: mil -> px (12 px/mm) ----
SCALE = 12 * 0.0254  # px per mil
X0, Y0 = 1000, 528
BX0, BY0, BX1, BY1 = 1000, 528, 4937, 3677
W = int((BX1 - BX0) * SCALE) + 80
H = int((BY1 - BY0) * SCALE) + 80
OFFX, OFFY = 40, 40
def P(x, y):
    return (OFFX + (x - X0) * SCALE, OFFY + (y - Y0) * SCALE)

img = Image.new('RGB', (W, H), (250, 250, 248))
dr = ImageDraw.Draw(img, 'RGBA')
try:
    font = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 13)
    font_s = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 10)
except Exception:
    font = ImageFont.load_default()
    font_s = font

def rot(px, py, ang):
    a = math.radians(ang)
    c, s = math.cos(a), math.sin(a)
    return (px * c - py * s, px * s + py * c)

def parse_poly_path(p):
    if p and isinstance(p[0], list): p = p[0]
    pts = []
    i = 0
    while i < len(p):
        v = p[i]
        if isinstance(v, (int, float)):
            if i + 1 < len(p) and isinstance(p[i+1], (int, float)):
                pts.append((v, p[i+1])); i += 2
            else: i += 1
        elif v == 'L': i += 1
        elif v == 'C': i += 7
        elif v == 'ARC':
            i += 1
            while i < len(p) and isinstance(p[i], (int, float)): i += 1
        else: i += 1
    return pts

# board outline
outline = None
for r in pcb:
    if r['h']['type'] == 'POLY' and r['d'].get('layerId') == 11:
        outline = parse_poly_path(r['d']['path'])
if outline:
    dr.polygon([P(x, y) for x, y in outline], fill=(255, 255, 255, 255), outline=(20, 20, 20, 255))

# pour (bottom)
for r in pcb:
    if r['h']['type'] == 'POUR':
        d = r['d']
        if d.get('layerId') == 2:
            path = parse_poly_path(d.get('path'))
            if path:
                dr.polygon([P(x, y) for x, y in path], fill=(120, 200, 140, 70), outline=(60, 150, 90, 120))

# bottom traces
for r in pcb:
    if r['h']['type'] == 'LINE' and r['d'].get('layerId') == 2:
        d = r['d']
        x1, y1 = P(d['startX'], d['startY']); x2, y2 = P(d['endX'], d['endY'])
        wpx = max(1, d['width'] * SCALE)
        dr.line([x1, y1, x2, y2], fill=(40, 90, 200, 190), width=max(1, int(round(wpx))))
        rr = wpx / 2
        dr.ellipse([x1-rr, y1-rr, x1+rr, y1+rr], fill=(40, 90, 200, 190))
        dr.ellipse([x2-rr, y2-rr, x2+rr, y2+rr], fill=(40, 90, 200, 190))

# top traces
for r in pcb:
    if r['h']['type'] == 'LINE' and r['d'].get('layerId') == 1:
        d = r['d']
        x1, y1 = P(d['startX'], d['startY']); x2, y2 = P(d['endX'], d['endY'])
        wpx = max(1, d['width'] * SCALE)
        dr.line([x1, y1, x2, y2], fill=(205, 50, 40, 210), width=max(1, int(round(wpx))))
        rr = wpx / 2
        dr.ellipse([x1-rr, y1-rr, x1+rr, y1+rr], fill=(205, 50, 40, 210))
        dr.ellipse([x2-rr, y2-rr, x2+rr, y2+rr], fill=(205, 50, 40, 210))

# pads
def draw_pad(dr, shape_pts, fill, outline_c):
    dr.polygon(shape_pts, fill=fill, outline=outline_c)

for c in comps:
    fp = fp_by.get(c['fp'])
    if not fp: continue
    for r in fp['recs']:
        if r['h']['type'] != 'PAD': continue
        p = r['d']
        dp = p.get('defaultPad', {})
        t = dp.get('padType')
        cx, cy = P(c['x'] + rot(p['centerX'], p['centerY'], c['angle'])[0], c['y'] + rot(p['centerX'], p['centerY'], c['angle'])[1])
        # net
        net = padnet.get(str(c['id']) + '|' + str(p.get('num')) + '|' + str(r['h'].get('id')), '')
        is_top = p.get('layerId') in (1, 12)
        is_bot = p.get('layerId') in (2, 12)
        fill = (215, 60, 45, 235) if is_top and not is_bot else ((40, 90, 200, 220) if is_bot and not is_top else (140, 100, 60, 230))
        oc = (120, 30, 20, 255) if is_top and not is_bot else ((20, 50, 130, 255) if is_bot and not is_top else (70, 50, 20, 255))
        if t == 'POLYGON':
            local = parse_poly_path(dp.get('path', []))
            pts = []
            for lx, ly in local:
                rx, ry = rot(lx, ly, c['angle'])
                pts.append(P(c['x'] + rx, c['y'] + ry))
            if len(pts) >= 3:
                draw_pad(dr, pts, fill, oc)
        else:
            w = dp.get('width', 0); h = dp.get('height', 0)
            if not w or not h: continue
            ang = c['angle'] + p.get('padAngle', 0)
            if t in ('ELLIPSE', 'OVAL', 'CIRCLE'):
                pts = []
                for k in range(28):
                    th = 2 * math.pi * k / 28
                    rx, ry = rot(w / 2 * math.cos(th), h / 2 * math.sin(th), ang)
                    pts.append((cx + rx * SCALE, cy + ry * SCALE))
                dr.polygon(pts, fill=fill, outline=oc)
            else:
                pts = []
                for lx, ly in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
                    rx, ry = rot(lx, ly, ang)
                    pts.append((cx + rx * SCALE, cy + ry * SCALE))
                dr.polygon(pts, fill=fill, outline=oc)
        # hole
        hole = p.get('hole')
        if hole and hole.get('width', 0) > 0:
            hw = hole['width'] * SCALE; hh = hole['height'] * SCALE
            if hole.get('holeType') == 'SLOT':
                dr.ellipse([cx - hw/2, cy - hh/2, cx + hw/2, cy + hh/2], fill=(255, 255, 255, 255), outline=(40, 40, 40, 255))
            else:
                r0 = max(hw, hh) / 2
                dr.ellipse([cx - r0, cy - r0, cx + r0, cy + r0], fill=(255, 255, 255, 255), outline=(40, 40, 40, 255))

# vias
for r in pcb:
    if r['h']['type'] == 'VIA':
        d = r['d']
        cx, cy = P(d['centerX'], d['centerY'])
        vr = d['viaDiameter'] / 2 * SCALE
        hr = d['holeDiameter'] / 2 * SCALE
        dr.ellipse([cx-vr, cy-vr, cx+vr, cy+vr], fill=(190, 150, 60, 235), outline=(90, 70, 20, 255))
        dr.ellipse([cx-hr, cy-hr, cx+hr, cy+hr], fill=(255, 255, 255, 255))

# silkscreen strings
for r in pcb:
    if r['h']['type'] == 'STRING':
        d = r['d']
        if d.get('layerId') == 3:
            x, y = P(d.get('x', 0), d.get('y', 0))
            txt = d.get('string', '')
            try: dr.text((x - len(txt)*3, y - 6), txt, fill=(60, 60, 60, 200), font=font_s)
            except Exception: pass

# mounting holes (board-level PAD)
for r in pcb:
    if r['h']['type'] == 'PAD':
        d = r['d']
        cx, cy = P(d.get('centerX', 0), d.get('centerY', 0))
        dp = d.get('defaultPad', {})
        w = dp.get('width', 0) * SCALE; h = dp.get('height', 0) * SCALE
        dr.ellipse([cx - w/2, cy - h/2, cx + w/2, cy + h/2], outline=(90, 90, 90, 255), width=2)
        hole = d.get('hole')
        if hole and hole.get('width', 0) > 0:
            hr = max(hole['width'], hole['height']) / 2 * SCALE
            dr.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=(240, 240, 235, 255), outline=(40, 40, 40, 255))

# component designators
for c in comps:
    x, y = P(c['x'], c['y'])
    des = c['des']
    if des in ('U1','U2','U3','U4','U5','U6','U7','U8','L1','J_USB','J_PWR','J_LED','J_TRIG','J_MCU_L','J_MCU_R','J_EXP1','J_EXP2','Q1','Q2','Q3','Q4','Q5','Q6','Q7'):
        dr.text((x + 4, y - 16), des, fill=(0, 0, 0, 255), font=font)

# frame + legend
dr.text((OFFX + 5, OFFY + 5), 'LED Driver PCB2 (LED驱动板-3_PCB2左右接口版)  top=red  bottom=blue  pour=green  holes=gray', fill=(0, 0, 0, 255), font=font)
outpath = os.path.join(D, 'preview.png')
img.save(outpath)
print('saved', outpath, img.size, 'comps', len(comps))
