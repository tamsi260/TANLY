# -*- coding: utf-8 -*-
"""
V5.3 光源板双板几何布局与布线定义 (layout.py)
- PCB1: 单面 1.0 mm 铝基板, 14 × Cree XLamp XP-E2 官方推荐焊盘 (CLD-DS56 Rev 17 p.38)
        JA/JB: 1.0 mm 14P 1A 卧贴下接 ZIF FPC, 板舌 21.5 × ±24.5 mm
        单面走线 0.30 mm, 零过孔, 零交叉, 含 '+' 阳极丝印与 3 颗 Fiducial
- PCB3: 双面 1.6 mm FR-4, 1.0 mm 14P 1A 卧贴下接 ZIF FPC (适配市售 0.10 mm 铜同向 Type-A FFC)
        JA3/JB3 与 PCB1 翻面后 3D X 坐标严格 1:1 一一对应 (消除直通 FFC 错位)
        双面欧氏 45° 切线换序布线 (Top=1, Bottom=2), 过孔 Ø0.30/0.60 与 Ø0.35/0.60 mm (单孔载流 ≥1.257 A)
        通道走线 0.38 mm, V_COM 干线 0.80 mm (支线 0.40 mm)
        保留右侧 J1 (PH2.0-8P) 与 PCB2 驱动板 100% 兼容
        纯被动散热 (7 片宽间隙鳍片压盖), 不设风扇安装孔
"""
from pathlib import Path
import sys
import math
import csv
from math import cos, sin, radians, degrees, acos, asin, tan, hypot, copysign

temp = Path('C:/Users/mm/AppData/Local/Temp')
sys.path[:0] = [str(temp / 'v5sh'), str(temp / 'tb_cad_fast1220')]
import shapely as sh
from shapely.geometry import Polygon, Point, LineString, box

root = Path(__file__).resolve().parent.parent.parent
v4 = next((root / '99_历史方案归档_V1至V4E_勿下单').glob('10_*'))

R = 12.5
TAB_HALF_W = 10.75   # 板舌总宽 21.5 mm
TAB_Y_OUT = 24.5     # 板舌外缘 ±24.5 mm
FPC_ROW_Y = 20.30    # FPC 信号焊盘中心距圆心 Y 坐标


def xy(r, t):
    return r * cos(radians(t)), r * sin(radians(t))


holes = [xy(20.35, t) for t in [45, 135, 225, 315]]
fan_holes = []

# 3 颗光学定位基准点 (Fiducial: Ø1.0 mm 铜盘 / Ø2.0 mm 阻焊开窗)
fiducials = {
    1: [(-17.8, 7.5), (17.8, 7.5), (0.0, -17.8)],
    3: [(-17.8, 7.5), (-17.8, -7.5), (17.5, -13.0)],
}

leds = list(csv.reader(open(v4 / 'LED_定位与极性.csv', encoding='utf-8-sig')))[1:]
leds.sort(key=lambda l: float(l[5]) % 360)


def rect(w, h):
    return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]


def rotate(p, t):
    x, y = p
    a, b = xy(1, t)
    return a * x - b * y, a * y + b * x


def board(n):
    p = Point(0, 0).buffer(22.5, quad_segs=64).intersection(box(-26, -29, 29.5, 29))
    for sign in (1, -1):
        p = p.union(box(-TAB_HALF_W, sign * 19.0, TAB_HALF_W, sign * TAB_Y_OUT))
    if n == 3:
        p = p.union(box(18.0, -11.0, 29.5, 11.0))
    return p


# Cree XLamp XP-E2 官方推荐焊盘 (CLD-DS56 Rev 17 p.38)
# 总外跨 3.30 × 3.30 mm; 电极 0.50 × 3.30 mm @ X = ±1.40 mm; 中心电中性热焊盘 1.30 × 3.30 mm
# 电极-热焊盘间隙 = 1.15 - 0.65 = 0.50 mm
xpe2_k_pad = [(1.15, -1.65), (1.65, -1.65), (1.65, 1.65), (1.15, 1.65)]
xpe2_a_pad = [(-1.65, -1.65), (-1.15, -1.65), (-1.15, 1.65), (-1.65, 1.65)]
xpe2_th_pad = [(-0.65, -1.65), (0.65, -1.65), (0.65, 1.65), (-0.65, 1.65)]

# 向后兼容别名
ledshape = xpe2_k_pad
thermal = xpe2_th_pad


def make(n):
    components = []
    copper = []
    routes = []
    pins = []
    tp = []
    silk = []
    via = []

    def part(ref, kind, x, y, t, arr):
        components.append((ref, kind, x, y, t, arr))
        for j, (a, b, poly, net) in enumerate(arr):
            g = Polygon([(x + u, y + v) for u, v in [rotate((a + u, b + v), t) for u, v in poly]])
            copper.append((net, g, 1, f"{ref}_{j + 1}"))

    def wire(net, w, L, layer=1):
        routes.append((net, w, L, layer))
        copper.append((net, LineString(L).buffer(w / 2), layer, 'wire'))

    def add_via(net, x, y, hole_d=0.35, pad_d=0.60):
        """放置 Øhole_d / Øpad_d mm 金属化过孔 (layer=0 表示贯通 Top=1 与 Bottom=2)."""
        vx, vy = round(x, 4), round(y, 4)
        via.append((net, vx, vy, hole_d, pad_d))
        copper.append((net, Point(vx, vy).buffer(pad_d / 2), 0, 'via'))

    def _clean_pts(L):
        pts = [L[0]]
        for pt in L[1:]:
            if hypot(pt[0] - pts[-1][0], pt[1] - pts[-1][1]) > 1e-4:
                pts.append(pt)
        return pts

    def wire_clean(net, w, L, layer=1):
        pts = _clean_pts(L)
        if len(pts) >= 2:
            routes.append((net, w, pts, layer))
            copper.append((net, LineString(pts).buffer(w / 2), layer, 'wire'))

    if n == 1:
        for i, l in enumerate(leds):
            d = l[0]
            t = i * 180.0 / 7.0
            part(
                d, 'LED_XPE2_3535', *xy(R, t), t,
                [
                    (0, 0, xpe2_k_pad, d + '_K'),
                    (0, 0, xpe2_a_pad, d + '_A'),
                    (0, 0, xpe2_th_pad, 'TH_' + d),
                ]
            )
            silk.append((d, *xy(R - 3.3, t)))
            # '+' 阳极丝印标记 (位于内侧 -X 方向)
            silk.append(('+', *xy(R - 2.2, t)))

    # 若为 PCB3，直接从 PCB1 推导 3D 翻面后的 X 坐标 -> 网络映射，确保同向 Type-A FFC 100% 物理 1:1 对应
    pcb1_map = {}
    if n == 3:
        _, _, _, p1, *_ = make(1)
        for J1_name, _pin1, d1, pol1, _net1, x1, _y1 in p1:
            ch1 = int(next(l[1] for l in leds if l[0] == d1))
            net3 = ('V_COM' if pol1 == 'A' else f'CH{ch1}_MID') if J1_name == 'JA' else (f'CH{ch1}_MID' if pol1 == 'A' else f'CH{ch1}_N')
            pcb1_map[(J1_name, round(x1, 2))] = (d1, pol1, ch1, net3)

    for sign, J in [(1, 'JA'), (-1, 'JB')]:
        a = []
        A = (sign == 1)
        count = 14
        off = 0.0
        S = sign if n == 1 else -sign
        for k in range(count):
            if n == 1:
                i = k // 2 + (0 if A else 7)
                l = leds[i]
                d = l[0]
                pol = 'KA'[k % 2]
                net = d + '_' + pol
                x = off + sign * ((count - 1) / 2.0 - k)
            else:
                x = -6.5 + k
                d, pol, _ch, net = pcb1_map[(J, round(x, 2))]
            y = S * FPC_ROW_Y
            pin = round((count + 1) / 2.0 - S * (x - off))
            a.append(((count + 1) / 2.0 - pin, 0, rect(0.60, 1.80), net))
            pins.append((J, pin, d, pol, net, x, y))

            if n == 1:
                t = (i % 7) * 180.0 / 7.0
                u = t + (180.0 / 14.0 if pol == 'A' else 0.0)
                r = 14.8 + 0.53 * (6 - k if k < 7 else k - 7)
                L = [(R + 1.40, 0)] if pol == 'K' else [(R - 1.40, 0), (R - 1.40, (R - 1.40) * tan(radians(180.0 / 14.0)))]
                end = degrees(acos(max(-1.0, min(1.0, x * sign / r))))
                L = [rotate(p, t) for p in L] + [xy(r, u + (end - u) * j / 32.0) for j in range(33)] + [(x * sign, FPC_ROW_Y)]
                wire(net, 0.30, [(sign * X, sign * Y) for X, Y in L], layer=1)

        span = (count - 1) / 2.0 + 2.30  # 6.5 + 2.30 = 8.80 mm (焊耳外缘 ±9.70 mm, 总宽 19.4 mm < 21.5 mm)
        a = sorted(a, key=lambda item: -item[0]) + [
            (px, 2.35, rect(1.80, 2.50), f"{J}_MP{j}")
            for j, px in enumerate([-span, span])
        ]
        part(J, 'FPC_1.0mm_14P_1A_BC', off, S * FPC_ROW_Y, 0 if S == 1 else 180, a)
        silk.extend([(J, off - span - 0.6, 17.6 * S), ('1', off + (span - 1.8) * S, 19.0 * S)])

    if n == 3:
        part(
            'J1', 'PH2-8P', 20.875, 0, 0,
            [(0, -7 + 2 * i, rect(3.0, 0.9), f'CH{i}_N' if i else 'V_COM') for i in range(8)]
            + [(6.25, y, rect(3.2, 0.8), f'MP{j}') for j, y in enumerate([9.3, -9.3])]
        )
        silk += [('1', 23.6, -7), ('J1', 24.0, 0)]

        ja_x_mid = {}
        jb_x_mid = {}
        jb_x_n = {}
        ja_x_vcom = []
        for (J_name, x_val), (_d, _pol, ch_val, net3) in pcb1_map.items():
            if J_name == 'JA':
                if net3 == 'V_COM':
                    ja_x_vcom.append(x_val)
                else:
                    ja_x_mid[ch_val] = x_val
            else:
                if net3.endswith('_MID'):
                    jb_x_mid[ch_val] = x_val
                else:
                    jb_x_n[ch_val] = x_val
        ja_x_vcom.sort()

        R_ARCS = [13.25 + 0.62 * k for k in range(7)]  # 13.25 .. 16.97 mm
        Y_N = [13.06 + 0.71 * k for k in range(9)]     # 13.06 .. 18.74 mm (9 rows)
        Y_S = [-(13.06 + 0.71 * k) for k in range(7)]  # -13.06 .. -17.32 mm (7 rows)
        SQ2 = math.sqrt(2.0)

        # 1. V_COM: JA3 Top stems -> via (Ø0.35/0.60) -> Bottom 0.80 mm bus @ Y=-18.55 -> R=15.40 -> dual vias @ J1 Pin 1
        for x in ja_x_vcom:
            wire_clean('V_COM', 0.40, [(x, -FPC_ROW_Y), (x, -18.55)], layer=1)
            add_via('V_COM', x, -18.55, 0.35, 0.60)
            pin_no = round(7.5 + x)
            tp.append(('V_COM', x, -18.55, f'T{pin_no:02d}'))
        r_v = 15.40
        ang_v1 = -degrees(acos(8.0 / r_v))
        ang_v2 = -degrees(asin(7.0 / r_v))
        wire_clean(
            'V_COM', 0.80,
            [(ja_x_vcom[0], -18.55), (ja_x_vcom[-1], -18.55), (7.6, -16.8), (8.0, -13.16)]
            + [xy(r_v, ang_v1 + (ang_v2 - ang_v1) * k / 32.0) for k in range(33)]
            + [(17.6, -7.0)],
            layer=2,
        )
        add_via('V_COM', 17.6, -7.38, 0.35, 0.60)
        add_via('V_COM', 17.6, -6.62, 0.35, 0.60)
        wire_clean('V_COM', 0.80, [(17.6, -7.38), (17.6, -6.62)], layer=2)
        wire_clean('V_COM', 0.80, [(17.6, -7.38), (17.6, -6.62)], layer=1)
        wire_clean('V_COM', 0.80, [(17.6, -7.0), (20.875, -7.0)], layer=1)

        # 2. CHx_MID: Top stems -> vias -> Bottom 45°-tangent Left arcs (R=13.25..16.97)
        mid_order = [7, 1, 2, 4, 5, 6, 3]
        mid_north_row = {7: 0, 1: 1, 2: 2, 4: 4, 5: 5, 6: 6, 3: 7}
        n_north_row = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 8}

        for idx, ch in enumerate(mid_order):
            net = f'CH{ch}_MID'
            r = R_ARCS[idx]
            yn = Y_N[mid_north_row[ch]]
            ys = Y_S[idx]
            xa = ja_x_mid[ch]
            xb = jb_x_mid[ch]

            wire_clean(net, 0.38, [(xb, FPC_ROW_Y), (xb, yn)], layer=1)
            add_via(net, xb, yn, 0.35, 0.60)
            tp.append((net, xb, yn, f'T{14 + round(7.5 - xb):02d}'))

            wire_clean(net, 0.38, [(xa, -FPC_ROW_Y), (xa, ys)], layer=1)
            add_via(net, xa - 0.35, ys, 0.30, 0.60)
            add_via(net, xa + 0.35, ys, 0.30, 0.60)
            wire_clean(net, 0.38, [(xa - 0.35, ys), (xa + 0.35, ys)], layer=1)
            wire_clean(net, 0.38, [(xa - 0.35, ys), (xa + 0.35, ys)], layer=2)
            tp.append((net, xa, ys, f'T{round(7.5 + xa):02d}'))

            x_tan_n = yn - r * SQ2
            x_tan_s = -ys - r * SQ2
            arc_pts = [xy(r, 135.0 + 90.0 * k / 48.0) for k in range(49)]
            wire_clean(net, 0.38, [(xb, yn), (x_tan_n, yn)] + arc_pts + [(x_tan_s, ys), (xa, ys)], layer=2)

        # 3. CHx_N: Top stems -> vias -> Bottom 45°-tangent Right arcs -> dual vias @ J1
        for ch in range(1, 8):
            idx = ch - 1
            net = f'CH{ch}_N'
            r = R_ARCS[idx]
            yn = Y_N[n_north_row[ch]]
            xb = jb_x_n[ch]
            yj = 2 * idx - 5

            wire_clean(net, 0.38, [(xb, FPC_ROW_Y), (xb, yn)], layer=1)
            add_via(net, xb, yn, 0.35, 0.60)
            tp.append((net, xb, yn, f'T{14 + round(7.5 - xb):02d}'))

            if ch == 7:
                ang_n = 36.0
                pts_n_lead = [(xb, yn), (7.50, yn)]
            else:
                ang_n = 45.0
                pts_n_lead = [(xb, yn), (r * SQ2 - yn, yn)]

            ang_j = degrees(asin(max(-1.0, min(1.0, yj / r))))
            arc_pts = [xy(r, ang_n + (ang_j - ang_n) * k / 40.0) for k in range(41)]
            x_via_j = 18.00
            wire_clean(net, 0.38, pts_n_lead + arc_pts + [(x_via_j, yj)], layer=2)
            add_via(net, x_via_j, yj - 0.36, 0.30, 0.60)
            add_via(net, x_via_j, yj + 0.36, 0.30, 0.60)
            wire_clean(net, 0.38, [(x_via_j, yj - 0.36), (x_via_j, yj + 0.36)], layer=2)
            wire_clean(net, 0.38, [(x_via_j, yj - 0.36), (x_via_j, yj + 0.36)], layer=1)
            wire_clean(net, 0.38, [(x_via_j, yj), (20.875, yj)], layer=1)

        tp.sort(key=lambda item: item[3])

    return components, copper, routes, pins, tp, silk, via, wire


def errors(c):
    results = []
    for j, (n, g, k, s) in enumerate(c):
        for m, h, l, u in c[:j]:
            if m != n and (l == k or not l * k):
                d = g.distance(h)
                if d < 0.197:
                    results.append((n, m, s, u, round(d, 4)))
    return results


def hole_clearance(n, c):
    hlist = [(x, y, 1.40, 'MH') for x, y in holes]
    min_d = 999.0
    worst = None
    for net, g, lyr, tag in c:
        for hx, hy, hr, hname in hlist:
            d = g.distance(Point(hx, hy)) - hr
            if d < min_d:
                min_d = d
                worst = (net, tag, hname, round(d, 4))
    return min_d, worst


def full(n):
    C, c, r, p, tp, s, v, wire = make(n)
    errs = errors(c)
    print(f'PCB{n}: shorts/clear<0.197={len(errs)}, vias={len(v)}, fiducials={len(fiducials[n])}')
    if errs:
        print('  FIRST ERRS:', errs[:10])
    # 层感知单孤岛连通性校验
    for net in sorted(set(m for m, *_ in c)):
        parts = [(g, k) for m, g, k, u in c if m == net]
        S = [parts.pop()]
        changed = True
        while changed:
            changed = False
            for h, l in parts[:]:
                if any((k == l or k * l == 0) and g.intersects(h) for g, k in S):
                    S.append((h, l))
                    parts.remove((h, l))
                    changed = True
        assert not parts, f'PCB{n} disconnected net: {net} ({len(parts)} unlinked pieces)'
    md, w = hole_clearance(n, c)
    print(f'PCB{n}: min hole clearance = {md:.3f} mm {w}')
    return C, c, r, p, tp, s, v


def verify_ffc_circuit(p1, p3):
    """端到端校核: J1 -> PCB3 -> 直通同向 Type-A FFC (3D 同 X 坐标) -> PCB1 -> 14 颗 XP-E2."""
    p1_by_jx = {(J, round(x, 2)): (d, pol, net) for J, _pin, d, pol, net, x, _y in p1}
    p3_by_jx = {(J, round(x, 2)): net for J, _pin, _d, _pol, net, x, _y in p3}
    led_nets = {}
    for (J, x), (d, pol, _net1) in p1_by_jx.items():
        net3 = p3_by_jx[(J, x)]
        led_nets.setdefault(d, {})[pol] = (J, x, net3)
    results = []
    for ch in range(1, 8):
        ch_leds = [l[0] for l in leds if int(l[1]) == ch]
        d_first = [d for d in ch_leds if led_nets[d]['A'][2] == 'V_COM']
        d_second = [d for d in ch_leds if led_nets[d]['K'][2] == f'CH{ch}_N']
        ok = (
            len(d_first) == 1
            and len(d_second) == 1
            and d_first[0] != d_second[0]
            and led_nets[d_first[0]]['K'][2] == f'CH{ch}_MID'
            and led_nets[d_second[0]]['A'][2] == f'CH{ch}_MID'
        )
        assert ok, f'CH{ch} FFC continuity failed: {[(d, led_nets[d]) for d in ch_leds]}'
        results.append((ch, d_first[0], d_second[0], ok))
    return results


if __name__ == '__main__':
    A = {}
    for n in (1, 3):
        C, c, r, p, tp, s, v = full(n)
        A[n] = (C, c, r, p, tp, s, v)
        min_cc = min(
            g.distance(h)
            for j, (a, g, k, _) in enumerate(c)
            for b, h, l, _ in c[:j]
            if a != b and (k == l or k * l == 0)
        )
        print(f'PCB{n}: min copper-to-copper clearance = {min_cc:.4f} mm')
        brd = board(n)
        oob = [tag for _net, g, _lyr, tag in c if not brd.contains(g)]
        assert not oob, f'PCB{n} out of board: {oob[:5]}'
    res = verify_ffc_circuit(A[1][3], A[3][3])
    print(f'FFC 7-channel end-to-end circuit check: {len(res)}/7 PASS {[f"CH{c}:{a}->{b}" for c,a,b,_ in res]}')
