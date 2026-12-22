import json
import uuid
import zipfile
from math import hypot
from pathlib import Path
from layout import *
from shapely.geometry import Polygon

z = zipfile.ZipFile(next((root / '02_现役驱动板_PCB2_EDA与返修' / '01_EDA工程与BOM').glob('Pro*.epro2')))
s = z.read(next(k for k in z.namelist() if k.endswith('epru'))).decode()
D = []
for l in s.splitlines():
    if not l.startswith('{"type"'):
        continue
    a, b = l[:-1].split('||', 1)
    a = json.loads(a)
    if a['type'] == 'DOCHEAD':
        d = []
        D.append(d)
    d.append((a, b))


def docs(t):
    return [d for d in D if json.loads(d[0][1])['docType'] == t]


def rows(d, t):
    return [(a, json.loads(b or '{}')) for a, b in d if a['type'] == t]


d = docs('PCB')[0]


def uid():
    return uuid.uuid4().hex[:16]


def dump(o):
    return json.dumps(o, ensure_ascii=False, separators=(',', ':'))


def mil(x):
    return round(x / 0.0254, 4)


def pos(x):
    return round(2000 + x / 0.0254, 4)


def path(P, F=pos):
    a = [F(t) for p in P for t in p]
    return a[:2] + ['L'] + a[2:]


def proto(t):
    return rows(d, t)[0][1]


def rec(a, b):
    return dump(a) + '||' + (b if isinstance(b, str) else dump(b)) + '|'


docsout = []
fps = {}
ids = {}
ticket = 12072
lines = []
head = {}


def begin(t, doc_id, title, single_layer=False, **kw):
    global lines, head, ticket
    head = dict(json.loads(d[0][1]), docType=t, uuid=doc_id)
    ticket = 12072
    lines = []
    if t in ['PCB', 'FOOTPRINT']:
        src = d if t == 'PCB' else docs(t)[0]
        for a, b in src:
            if a['type'] in ['LAYER', 'PRIMITIVE', 'CANVAS', 'ACTIVE_LAYER', 'RULE_TEMPLATE', 'RULE', 'LAYER_PHYS', 'SILK_OPTS', 'PREFERENCE', 'PANELIZE']:
                if single_layer and t == 'PCB':
                    obj = json.loads(b)
                    if a['type'] == 'LAYER' and obj.get('layerId') in (2, 4, 6, 8, 10):
                        obj['use'] = False
                        obj['show'] = False
                        lines.append(rec(a, obj))
                        continue
                    if a['type'] == 'LAYER_PHYS':
                        lid = json.loads(a['id'])[1] if isinstance(a['id'],str) else a['id'][1]
                        if lid in (2, 4, 6, 8):
                            continue
                        if lid == 361:
                            obj['material'] = 'Aluminum'
                            obj['thickness'] = mil(0.955)
                            lines.append(rec(a, obj))
                            continue
                lines.append(rec(a, b))
    add('META', dict(title=title, **kw), 'META')


def add(t, b, id=None):
    global ticket
    ticket += 1
    lines.append(rec(dict(type=t, ticket=ticket, id=id or uid()), b))


def end():
    docsout.append('\n'.join([rec(dict(type='DOCHEAD', ticket=ticket + 1), head)] + lines))


A = {n: full(n) for n in [1, 3]}

# 生成封装库 FOOTPRINT
verify_ffc_circuit(A[1][3],A[3][3])
for n,(C,c,*_) in A.items():
    assert not errors(c) and all(board(n).covers(g) for net,g,*_ in c), errors(c)[:5]
    for ref, kind, x, y, t, arr in C:
        if kind in fps:
            continue
        fps[kind] = uid()
        begin('FOOTPRINT', fps[kind], kind, description='V5.5', tags=[], source='')
        for j, (u, v, poly, net) in enumerate(arr, 1):
            P = Polygon(poly)
            x0, y0, x1, y1 = P.bounds
            if len(poly) == 4:
                shape = dict(padType='RECT', width=mil(x1 - x0), height=mil(y1 - y0), radius=0)
            else:
                shape = dict(padType='POLYGON', path=path(poly + [poly[0]], mil))
            is_thermal = (kind == 'LED_3535_VENDOR' and j == 3)
            add(
                'PAD',
                dict(
                    proto('PAD'),
                    num=str(j),
                    layerId=1,
                    hole=None,
                    plated=True,
                    centerX=mil(u + (x0 + x1) / 2),
                    centerY=mil(v + (y0 + y1) / 2),
                    defaultPad=shape,
                    topSolderExpansion=mil(0.04),
                    topPasteExpansion=-mil(1.0) if is_thermal else 0,
                ),
                'e' + str(j),
            )
            # Cree CLD-DS56 Rev 17 p.38: 原生三段式分格热焊盘钢网 (1.01 × 0.75 mm × 3, 筋宽 0.25 mm)
            if is_thermal:
                for wy0 in (-1.375, -0.375, 0.625):
                    wy1 = wy0 + 0.75
                    wx0, wx1 = -0.46, 0.46
                    add(
                        'FILL',
                        dict(
                            groupId=0,
                            netName='',
                            layerId=7,
                            width=0.2,
                            fillStyle='SOLID',
                            path=[[mil(wx0), mil(wy0), 'L', mil(wx1), mil(wy0), mil(wx1), mil(wy1), mil(wx0), mil(wy1), mil(wx0), mil(wy0)]],
                            locked=False,
                            zIndex=1,
                            isBridgingCopper=False,
                            networkList=[],
                            refs=[],
                        ),
                    )
        end()

# 生成 BOARD + PCB 文档
for n, (C, c, r, p, tp, silk, V) in A.items():
    bid = uid()
    ids[n] = uid()
    begin('BOARD', bid, f'Board{n}', zIndex=n)
    end()
    begin('PCB', ids[n], f'PCB{n}_V5_5', single_layer=(n == 1), board=bid, parent='', source='', zIndex=n)
    for net in sorted(set(g[0] for g in c)):
        add('NET', proto('NET'), dump(['NET', net]))
        add('RULE_SELECTOR', {}, dump(['RULE_SELECTOR', ['NET', net]]))

    # 外框
    add('POLY', dict(proto('POLY'), path=path(board(n).exterior.coords), width=mil(0.1)))
    if n == 3:
        add('POLY', dict(proto('POLY'), path=['CIRCLE', 2000, 2000, mil(12.5)], width=mil(0.1)))

    # 主安装孔 MH1..MH4 (Ø2.8 mm 纯非金属化孔 NPTH, 无铜环)
    for j, (x, y) in enumerate(holes):
        add(
            'PAD',
            dict(
                proto('PAD'),
                num=f'MH{j + 1}',
                centerX=pos(x),
                centerY=pos(y),
                plated=False,
                hole=dict(holeType='ROUND', width=mil(2.8), height=mil(2.8)),
                defaultPad=dict(padType='ELLIPSE', width=mil(2.8), height=mil(2.8)),
            ),
        )

    # 3 颗光学定位基准点 Fiducial (Ø1.0 mm 铜 / Ø2.0 mm 阻焊开窗 / 无锡膏)
    for j, (x, y) in enumerate(fiducials[n]):
        add(
            'PAD',
            dict(
                proto('PAD'),
                num=f'FID{j + 1}',
                centerX=pos(x),
                centerY=pos(y),
                layerId=1,
                plated=True,
                hole=None,
                defaultPad=dict(padType='ELLIPSE', width=mil(1.0), height=mil(1.0)),
                topPasteExpansion=-mil(0.5),
                topSolderExpansion=mil(0.5),
            ),
        )

    # 器件与网络映射
    for ref, kind, x, y, t, arr in C:
        cid = uid()
        add('COMPONENT', dict(proto('COMPONENT'), x=pos(x), y=pos(y), angle=round(t, 6), attrs={'Unique ID': cid}, pinSwapInfo={}), cid)
        for j, (_, _, _, net) in enumerate(arr, 1):
            add('PAD_NET', dict(proto('PAD_NET'), padNet=net), dump(['PAD_NET', cid, str(j), 'e' + str(j)]))
        for key, value in [('Footprint', fps[kind]), ('Designator', ref), ('Name', kind)]:
            add('ATTR', dict(proto('ATTR'), parentId=cid, key=key, value=value, x=pos(x), y=pos(y), angle=0, valueVisible=False))

    # 走线
    for net, w, L, layer in r:
        for (x, y), (X, Y) in zip(L, L[1:]):
            if hypot(X - x, Y - y) > 0.0001:
                add('LINE', dict(proto('LINE'), netName=net, startX=pos(x), startY=pos(y), endX=pos(X), endY=pos(Y), layerId=layer, width=mil(w)))

    # 过孔 (PCB3 双层换序, Ø0.30/0.60 或 Ø0.35/0.60 mm)
    for net, x, y, hole_d, pad_d in V:
        add('VIA', dict(proto('VIA'), netName=net, centerX=pos(x), centerY=pos(y), holeDiameter=mil(hole_d), viaDiameter=mil(pad_d)))

    # 丝印，测试使用连接器焊脚
    if n==1:
        for label in json.loads(Path(__file__).with_name('silk.json').read_text()): add('STRING', label)
    for label, x, y in silk + ([] if n==1 else [('V5.5-3',-19,0)]):
        add('STRING', dict(proto('STRING'), text=label, x=pos(x - 0.27 * len(label)), y=pos(y - 0.38), fontSize=mil(0.76), strokeWidth=mil(0.125)))
    end()

out_dir = Path(__file__).resolve().parent
title = 'V5_5_3535_ESC01'
epro_path = out_dir.parent / f'{title}.epro2'
with zipfile.ZipFile(epro_path, 'w', zipfile.ZIP_DEFLATED) as f:
    f.writestr('project2.json', dump(dict(json.loads(z.read('project2.json')), title=title)))
    f.writestr(f'{title}.epru', '\n'.join(docsout) + '\n')

json.dump(ids, open(out_dir / 'ids_v5_5.json', 'w'))
print(f'Saved {epro_path.name} ({epro_path.stat().st_size / 1024:.1f} KB), footprints={list(fps.keys())}, ids={ids}')
