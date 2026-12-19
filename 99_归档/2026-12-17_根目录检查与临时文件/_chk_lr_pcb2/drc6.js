const fs = require('fs');
const path = require('path');
const dir = 'E:/比赛/挑战杯/_chk_lr_pcb2';
const epru = fs.readdirSync(dir).find(f => f.endsWith('.epru'));
const s = fs.readFileSync(path.join(dir, epru), 'utf8');
const rawLines = s.split(/\r?\n/);
let docs = [], cur = null;
for (const L of rawLines) {
  if (!L) continue;
  const i = L.indexOf('||');
  if (i < 0) continue;
  const h = JSON.parse(L.slice(0, i));
  const dstr = L.slice(i + 2).replace(/\|\s*$/, '');
  let d; try { d = JSON.parse(dstr); } catch (e) { d = dstr; }
  if (h.type === 'DOCHEAD') { cur = { head: { ...d, _h: h }, recs: [] }; docs.push(cur); }
  else if (cur) cur.recs.push({ h, d });
}
const pcbDoc = docs.filter(x => x.head.docType === 'PCB').find(x => x.head.uuid === '000e899bbf339f4e');
const pcbRecs = pcbDoc.recs;
const fpByUuid = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fpByUuid[d.head.uuid] = d;
const out = [];
const log = (...a) => { out.push(a.join(' ')); };

const EPS = 0.25;
function rot(px, py, ang) { const a = ang * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a); return [px * c - py * sn, px * sn + py * c]; }
function ptSegDist(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay; const l2 = dx * dx + dy * dy;
  let t = l2 ? ((px - ax) * dx + (py - ay) * dy) / l2 : 0; t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (ax + t * dx), py - (ay + t * dy));
}
function orient(ax, ay, bx, by, cx, cy) { return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax); }
function segIntersect(a, b, c, d) {
  const o1 = orient(a[0], a[1], b[0], b[1], c[0], c[1]);
  const o2 = orient(a[0], a[1], b[0], b[1], d[0], d[1]);
  const o3 = orient(c[0], c[1], d[0], d[1], a[0], a[1]);
  const o4 = orient(c[0], c[1], d[0], d[1], b[0], b[1]);
  if (((o1 > 0 && o2 < 0) || (o1 < 0 && o2 > 0)) && ((o3 > 0 && o4 < 0) || (o3 < 0 && o4 > 0))) return true;
  const on = (p, q, r) => Math.min(p[0], q[0]) - 1e-9 <= r[0] && r[0] <= Math.max(p[0], q[0]) + 1e-9 && Math.min(p[1], q[1]) - 1e-9 <= r[1] && r[1] <= Math.max(p[1], q[1]) + 1e-9;
  if (Math.abs(o1) < 1e-9 && on(a, b, c)) return true;
  if (Math.abs(o2) < 1e-9 && on(a, b, d)) return true;
  if (Math.abs(o3) < 1e-9 && on(c, d, a)) return true;
  if (Math.abs(o4) < 1e-9 && on(c, d, b)) return true;
  return false;
}
function segSegDist(a, b, c, d) {
  if (segIntersect(a, b, c, d)) return 0;
  return Math.min(ptSegDist(a[0], a[1], c[0], c[1], d[0], d[1]), ptSegDist(b[0], b[1], c[0], c[1], d[0], d[1]),
    ptSegDist(c[0], c[1], a[0], a[1], b[0], b[1]), ptSegDist(d[0], d[1], a[0], a[1], b[0], b[1]));
}
function pointInPoly(x, y, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const xi = pts[i][0], yi = pts[i][1], xj = pts[j][0], yj = pts[j][1];
    if (((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)) inside = !inside;
  }
  return inside;
}
function polyEdges(pts) { const e = []; for (let i = 0; i < pts.length; i++) e.push([pts[i], pts[(i + 1) % pts.length]]); return e; }
function ptPolyDist(x, y, pts) {
  if (pointInPoly(x, y, pts)) return -1;
  let m = Infinity;
  for (const [a, b] of polyEdges(pts)) m = Math.min(m, ptSegDist(x, y, a[0], a[1], b[0], b[1]));
  return m;
}
function bboxOf(shape) {
  if (shape.kind === 'circle') return [shape.c[0] - shape.r, shape.c[1] - shape.r, shape.c[0] + shape.r, shape.c[1] + shape.r];
  if (shape.kind === 'seg') { const h = shape.w / 2; return [Math.min(shape.a[0], shape.b[0]) - h, Math.min(shape.a[1], shape.b[1]) - h, Math.max(shape.a[0], shape.b[0]) + h, Math.max(shape.a[1], shape.b[1]) + h]; }
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of shape.pts) { if (p[0] < x0) x0 = p[0]; if (p[0] > x1) x1 = p[0]; if (p[1] < y0) y0 = p[1]; if (p[1] > y1) y1 = p[1]; }
  return [x0, y0, x1, y1];
}
function bboxGap(a, b) { return Math.max(0, Math.max(a[0] - b[2], b[0] - a[2]), Math.max(a[1] - b[3], b[1] - a[3])); }
function gap(s1, s2) {
  if (s1.kind === 'circle' && s2.kind === 'circle') return Math.hypot(s1.c[0] - s2.c[0], s1.c[1] - s2.c[1]) - s1.r - s2.r;
  if (s1.kind === 'circle' && s2.kind === 'seg') return ptSegDist(s1.c[0], s1.c[1], s2.a[0], s2.a[1], s2.b[0], s2.b[1]) - s1.r - s2.w / 2;
  if (s2.kind === 'circle' && s1.kind === 'seg') return gap(s2, s1);
  if (s1.kind === 'circle' && s2.kind === 'poly') return ptPolyDist(s1.c[0], s1.c[1], s2.pts) - s1.r;
  if (s2.kind === 'circle' && s1.kind === 'poly') return gap(s2, s1);
  if (s1.kind === 'seg' && s2.kind === 'seg') return segSegDist(s1.a, s1.b, s2.a, s2.b) - (s1.w + s2.w) / 2;
  if (s1.kind === 'seg' && s2.kind === 'poly') {
    if (pointInPoly(s1.a[0], s1.a[1], s2.pts) || pointInPoly(s1.b[0], s1.b[1], s2.pts)) return -1;
    for (const [e1, e2] of polyEdges(s2.pts)) if (segIntersect(s1.a, s1.b, e1, e2)) return -1;
    let m = Infinity; for (const [e1, e2] of polyEdges(s2.pts)) m = Math.min(m, segSegDist(s1.a, s1.b, e1, e2));
    return m - s1.w / 2;
  }
  if (s2.kind === 'seg' && s1.kind === 'poly') return gap(s2, s1);
  for (const p of s1.pts) if (pointInPoly(p[0], p[1], s2.pts)) return -1;
  for (const p of s2.pts) if (pointInPoly(p[0], p[1], s1.pts)) return -1;
  let m = Infinity;
  for (const [a, b] of polyEdges(s1.pts)) for (const [c, d] of polyEdges(s2.pts)) {
    if (segIntersect(a, b, c, d)) return -1;
    m = Math.min(m, segSegDist(a, b, c, d));
  }
  return m;
}

const attrsByParent = {};
for (const r of pcbRecs.filter(r => r.h.type === 'ATTR')) { const p = r.d.parentId; (attrsByParent[p] = attrsByParent[p] || []).push(r.d); }
const comps = pcbRecs.filter(r => r.h.type === 'COMPONENT').map(r => {
  const at = attrsByParent[r.h.id] || [];
  const get = k => { const a = at.find(x => x.key === k); return a ? a.value : null; };
  return { id: r.h.id, x: r.d.x, y: r.d.y, angle: r.d.angle || 0, layerId: r.d.layerId,
    designator: get('Designator'), footprint: get('Footprint'),
    deviceName: (() => { try { return JSON.parse(r.d.attrs.DeviceName).name; } catch (e) { return r.d.attrs.DeviceName; } })() };
});
const padNet = {};
for (const r of pcbRecs.filter(r => r.h.type === 'PAD_NET')) { const arr = JSON.parse(r.h.id); padNet[arr[1] + '|' + arr[2] + '|' + arr[3]] = r.d.padNet; }

const recTypes = {};
for (const r of pcbRecs) recTypes[r.h.type] = (recTypes[r.h.type] || 0) + 1;
log('PCB record types:', JSON.stringify(recTypes));

const items = [];
const holes = [];
let itemSeq = 0;
function parsePolyPath(pathArr) {
  const pts = [];
  let p = pathArr;
  if (Array.isArray(p) && Array.isArray(p[0])) p = p[0];
  if (!Array.isArray(p)) return pts;
  let i = 0;
  while (i < p.length) {
    if (typeof p[i] === 'number') { if (i + 1 < p.length && typeof p[i + 1] === 'number') { pts.push([p[i], p[i + 1]]); i += 2; } else i++; }
    else if (p[i] === 'L') { i++; }
    else if (p[i] === 'C') { i += 7; }
    else if (p[i] === 'ARC') { i += 1; while (i < p.length && typeof p[i] === 'number') i++; }
    else i++;
  }
  return pts;
}
function padShape(def, cx, cy, ang) {
  const t = def.padType;
  if (t === 'ELLIPSE' || t === 'OVAL' || t === 'CIRCLE') {
    const rx = def.width / 2, ry = def.height / 2; const pts = [];
    for (let i = 0; i < 24; i++) { const th = 2 * Math.PI * i / 24; const [dx, dy] = rot(rx * Math.cos(th), ry * Math.sin(th), ang); pts.push([cx + dx, cy + dy]); }
    return { kind: 'poly', pts };
  }
  const hw = def.width / 2, hh = def.height / 2;
  const pts = [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]].map(([x, y]) => { const [dx, dy] = rot(x, y, ang); return [cx + dx, cy + dy]; });
  return { kind: 'poly', pts };
}
function polyPtsPlacement(localPts, c) { return localPts.map(([x, y]) => { const [dx, dy] = rot(x, y, c.angle); return [c.x + dx, c.y + dy]; }); }
for (const c of comps) {
  const fp = fpByUuid[c.footprint];
  if (!fp) { log('MISSING FP', c.designator, c.footprint); continue; }
  for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
    const p = r.d;
    const net = padNet[c.id + '|' + p.num + '|' + r.h.id] || '';
    const [dx, dy] = rot(p.centerX, p.centerY, c.angle);
    const px = c.x + dx, py = c.y + dy;
    let shape, shapeNote;
    if (p.defaultPad.padType === 'POLYGON') {
      const local = parsePolyPath(p.defaultPad.path);
      shape = { kind: 'poly', pts: polyPtsPlacement(local, c) };
      shapeNote = 'poly' + local.length;
    } else {
      shape = padShape(p.defaultPad, px, py, c.angle + (p.padAngle || 0));
      shapeNote = p.defaultPad.padType;
    }
    const layers = p.layerId === 12 ? [1, 2] : (c.layerId === 2 ? [p.layerId === 1 ? 2 : p.layerId] : [p.layerId]);
    let hole = p.hole && p.hole.width > 0 ? { x: px, y: py, r: Math.max(p.hole.width, p.hole.height) / 2, plated: p.plated, padNet: net, what: `${c.designator}.${p.num}`, slot: p.hole.holeType === 'SLOT', holeDef: p.hole } : null;
    if (hole) holes.push(hole);
    items.push({ idx: itemSeq++, type: 'PAD', label: `${c.designator}.${p.num}`, net, layers, shape, x: px, y: py, comp: c, shapeNote });
  }
}
for (const r of pcbRecs) {
  const d = r.d;
  if (r.h.type === 'LINE') {
    const net = d.netName || '';
    if (![1, 2].includes(d.layerId)) continue;
    items.push({ idx: itemSeq++, type: 'LINE', label: `LINE(${net},w${d.width})@${d.startX},${d.startY}-${d.endX},${d.endY}`, net, layers: [d.layerId], shape: { kind: 'seg', a: [d.startX, d.startY], b: [d.endX, d.endY], w: d.width }, x: (d.startX + d.endX) / 2, y: (d.startY + d.endY) / 2 });
  } else if (r.h.type === 'VIA') {
    const net = d.netName || '';
    items.push({ idx: itemSeq++, type: 'VIA', label: `VIA(${net})@${d.centerX},${d.centerY}`, net, layers: [1, 2], shape: { kind: 'circle', c: [d.centerX, d.centerY], r: d.viaDiameter / 2 }, x: d.centerX, y: d.centerY });
    holes.push({ x: d.centerX, y: d.centerY, r: d.holeDiameter / 2, plated: true, padNet: net, what: 'VIA', slot: false });
  } else if (r.h.type === 'FILL') {
    const net = d.netName || '';
    if (![1, 2].includes(d.layerId)) continue;
    let pts;
    if (Array.isArray(d.path) && Array.isArray(d.path[0]) && d.path[0][0] === 'CIRCLE') {
      const [, cx, cy, rad] = d.path[0]; pts = [];
      for (let k = 0; k < 24; k++) pts.push([cx + rad * Math.cos(2 * Math.PI * k / 24), cy + rad * Math.sin(2 * Math.PI * k / 24)]);
    } else {
      pts = parsePolyPath(d.path);
    }
    if (pts.length >= 3) items.push({ idx: itemSeq++, type: 'FILL', label: `FILL(${net},L${d.layerId})`, net, layers: [d.layerId], shape: { kind: 'poly', pts }, x: pts[0][0], y: pts[0][1] });
  } else if (r.h.type === 'PAD') {
    if (d.hole && d.hole.width > 0) holes.push({ x: d.centerX, y: d.centerY, r: Math.max(d.hole.width, d.hole.height) / 2, plated: d.plated, padNet: d.netName || '', what: 'PAD.' + d.num, slot: d.hole.holeType === 'SLOT', holeDef: d.hole });
  }
}
for (const it of items) it.bbox = bboxOf(it.shape);
log('copper items:', items.length, 'holes:', holes.length);

// connectivity per net
function buildConnectivity(list, usePour) {
  const arr = list.slice();
  if (usePour && pourOutline && pourOutline.net === list[0].net) {
    arr.push({ idx: -1, type: 'POUR', label: `POUR(${list[0].net})`, net: list[0].net, layers: [pourOutline.layer], shape: { kind: 'poly', pts: pourOutline.pts }, x: 0, y: 0 });
  }
  const n = arr.length; const parent = Array.from({ length: n }, (_, i) => i);
  const find = i => parent[i] === i ? i : (parent[i] = find(parent[i]));
  const uni = (i, j) => { const a = find(i), b = find(j); if (a !== b) parent[a] = b; };
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const A = arr[i], B = arr[j];
    if (!A.layers.some(l => B.layers.includes(l))) continue;
    if (A.type === 'POUR' || B.type === 'POUR') continue; // handled after
    const bbA = A.bbox || bboxOf(A.shape), bbB = B.bbox || bboxOf(B.shape);
    if (bboxGap(bbA, bbB) > EPS) continue;
    if (gap(A.shape, B.shape) <= EPS) uni(i, j);
  }
  if (usePour && pourOutline) {
    const pi = arr.findIndex(x => x.type === 'POUR');
    if (pi >= 0) {
      for (let i = 0; i < n; i++) {
        if (i === pi) continue;
        const it = arr[i];
        if (!it.layers.includes(pourOutline.layer)) continue;
        let inside = false;
        if (it.shape.kind === 'poly') inside = it.shape.pts.some(p => pointInPoly(p[0], p[1], pourOutline.pts));
        else if (it.shape.kind === 'seg') inside = pointInPoly(it.shape.a[0], it.shape.a[1], pourOutline.pts) || pointInPoly(it.shape.b[0], it.shape.b[1], pourOutline.pts);
        else inside = pointInPoly(it.shape.c[0], it.shape.c[1], pourOutline.pts);
        if (inside) uni(pi, i);
      }
    }
  }
  return { arr, find };
}
const nets = {};
for (const it of items) { (nets[it.net] = nets[it.net] || []).push(it); }
const pour = pcbRecs.find(r => r.h.type === 'POUR');
const pourOutline = pour ? (() => { const p = pour.d.path[0]; const pts = parsePolyPath(p); return { net: pour.d.netName, layer: pour.d.layerId, pts }; })() : null;
log('POUR:', pour ? JSON.stringify({ net: pour.d.netName, layer: pour.d.layerId, pts: pourOutline.pts.length, rule: pour.d.rule, props: Object.keys(pour.d) }) : 'none');
log('NET count with items:', Object.keys(nets).length, 'declared:', pcbRecs.filter(r => r.h.type === 'NET').length);

log('\n===== CONNECTIVITY =====');
for (const netName of Object.keys(nets).sort()) {
  const list = nets[netName];
  const pads = list.filter(i => i.type === 'PAD');
  const res = buildConnectivity(list, false);
  const groups = new Map();
  res.arr.forEach((it, i) => { const r = res.find(i); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(it); });
  let pourNot = null;
  if (netName === 'GND' && pourOutline) {
    const r1 = buildConnectivity(list, true);
    const pi = r1.arr.findIndex(x => x.type === 'POUR');
    const root = r1.find(pi);
    pourNot = r1.arr.filter((it, i) => it.type === 'PAD' && r1.find(i) !== root).map(i => i.label);
    const others = r1.arr.filter((it, i) => it.type !== 'PAD' && it.type !== 'POUR' && r1.find(i) !== root).length;
    if (others) pourNot.push('nonpadNotWithPour=' + others);
  }
  const bad = [];
  if (groups.size > 1) {
    for (const g of groups.values()) {
      if (g.some(x => x.type === 'PAD')) {
        if (g.filter(x => x.type === 'PAD').length < pads.length || pads.length === 0) bad.push(`group pads=[${g.filter(x => x.type === 'PAD').map(p => p.label).join(',')}] others=${g.filter(x => x.type !== 'PAD').length}`);
      }
    }
  }
  if (groups.size > 1 || (pourNot && pourNot.length)) log(`NET ${netName}: pads=${pads.length} lines=${list.filter(i => i.type === 'LINE').length} vias=${list.filter(i => i.type === 'VIA').length} fills=${list.filter(i => i.type === 'FILL').length} groups=${groups.size} ${bad.join(' | ')} ${pourNot ? 'pourNot=' + JSON.stringify(pourNot) : ''}`);
}
log('\n===== NET SUMMARY =====');
for (const netName of Object.keys(nets).sort()) {
  const list = nets[netName];
  log(`${netName}: pads=${list.filter(i => i.type === 'PAD').length} lines=${list.filter(i => i.type === 'LINE').length} vias=${list.filter(i => i.type === 'VIA').length} fills=${list.filter(i => i.type === 'FILL').length}`);
}
const declNets = pcbRecs.filter(r => r.h.type === 'NET').map(r => JSON.parse(r.h.id)[1]);
log('DECLARED NETS WITHOUT COPPER:', JSON.stringify(declNets.filter(n => n && !nets[n])));
log('PADS WITH NO NET:', JSON.stringify(items.filter(i => i.type === 'PAD' && !i.net).map(i => i.label)));

// DRC clearance
log('\n===== DRC: line width < 5mil =====');
const thin = items.filter(i => i.type === 'LINE' && i.shape.w < 5);
for (const it of thin) log(' THIN', it.label);
if (!thin.length) log(' none');

log('\n===== DRC: copper clearance < 5mil (different net, same layer) =====');
const CL = 6.0;
const layerItems = { 1: items.filter(i => i.layers.includes(1)), 2: items.filter(i => i.layers.includes(2)) };
let clCount = 0;
const clearanceHits = [];
for (const l of [1, 2]) {
  const arr = layerItems[l];
  // sort by bbox x0 for sweep
  arr.sort((a, b) => a.bbox[0] - b.bbox[0]);
  for (let i = 0; i < arr.length; i++) {
    const A = arr[i];
    for (let j = i + 1; j < arr.length; j++) {
      const B = arr[j];
      if (B.bbox[0] > A.bbox[2] + CL) break;
      if (A.net === B.net && A.net !== '') continue;
      if (A.net === B.net && A.net === '') continue;
      if (bboxGap(A.bbox, B.bbox) >= CL) continue;
      if (!A.layers.some(x => B.layers.includes(x))) continue;
      const g = gap(A.shape, B.shape);
      if (g < CL - 1e-6) {
        clCount++;
        clearanceHits.push({ layer: l, gap: +g.toFixed(3), A: A.label, Anet: A.net, B: B.label, Bnet: B.net, Ax: +A.x.toFixed(1), Ay: +A.y.toFixed(1), Bx: +B.x.toFixed(1), By: +B.y.toFixed(1) });
      }
    }
  }
}
clearanceHits.sort((a, b) => a.gap - b.gap);
log('clearance violations (<5mil):', clCount);
for (const h of clearanceHits.slice(0, 120)) log(` L${h.layer} gap=${h.gap}mil  [${h.Anet}] ${h.A}@(${h.Ax},${h.Ay})  <->  [${h.Bnet}] ${h.B}@(${h.Bx},${h.By})`);
if (clearanceHits.length > 120) log(' ... total', clearanceHits.length);

log('\n===== DRC: trace width distribution =====');
const widths = {};
for (const it of items.filter(i => i.type === 'LINE')) { const k = it.layers[0] + ':w' + it.shape.w; widths[k] = (widths[k] || 0) + 1; }
log(JSON.stringify(widths));

log('\n===== DRC: via sizes =====');
const vias = items.filter(i => i.type === 'VIA');
const viaSizes = {};
for (const v of vias) { const k = (v.shape.r * 2) + 'mil'; viaSizes[k] = (viaSizes[k] || 0) + 1; }
log(JSON.stringify(viaSizes));
for (const r of pcbRecs.filter(r => r.h.type === 'VIA')) { const d = r.d; const ring = (d.viaDiameter - d.holeDiameter) / 2; if (ring < 3.9) log(' small ring', d.netName, d.centerX, d.centerY, d.viaDiameter, d.holeDiameter, ring); }

log('\n===== DRC: hole-to-hole < 11.811mil (0.3mm, all pads/vias, incl same net) =====');
let hhCount = 0; const hhHits = [];
const holesSorted = holes.slice().sort((a, b) => a.x - b.x);
for (let i = 0; i < holesSorted.length; i++) {
  const A = holesSorted[i];
  for (let j = i + 1; j < holesSorted.length; j++) {
    const B = holesSorted[j];
    if (B.x - A.x > 40) break;
    const dist = Math.hypot(A.x - B.x, A.y - B.y) - Math.max(A.r, B.r) * 0 - A.r - B.r;
    if (dist < 11.811) {
      hhCount++;
      hhHits.push({ gap: +dist.toFixed(2), A: A.what + '(' + A.padNet + ')', B: B.what + '(' + B.padNet + ')', Ax: +A.x.toFixed(1), Ay: +A.y.toFixed(1), Bx: +B.x.toFixed(1), By: +B.y.toFixed(1) });
    }
  }
}
hhHits.sort((a, b) => a.gap - b.gap);
log('hole-to-hole violations:', hhCount);
for (const h of hhHits.slice(0, 80)) log(` gap=${h.gap} ${h.A}@(${h.Ax},${h.Ay}) <-> ${h.B}@(${h.Bx},${h.By})`);

// board outline & copper outside
log('\n===== BOARD =====');
for (const r of pcbRecs.filter(r => ['OUTLINE', 'BOARD_OUTLINE', 'BOARD', 'REGION', 'CUTOUT', 'SLOT'].includes(r.h.type))) log('rec', r.h.type, JSON.stringify(r.d).slice(0, 400));
const outlineRecs = pcbRecs.filter(r => r.h.type === 'OUTLINE');
for (const r of outlineRecs) { log('OUTLINE', JSON.stringify(r.d).slice(0, 300)); }

// components outside outline rough check using board outline bbox if exists
const allB = items.map(i => i.bbox);
const minx = Math.min(...allB.map(b => b[0])), maxx = Math.max(...allB.map(b => b[2])), miny = Math.min(...allB.map(b => b[1])), maxy = Math.max(...allB.map(b => b[3]));
log('copper overall bbox (mil):', minx.toFixed(1), miny.toFixed(1), maxx.toFixed(1), maxy.toFixed(1));

fs.writeFileSync(path.join(dir, 'report_drc6.txt'), out.join('\n'), 'utf8');
console.log('DRC REPORT WRITTEN lines=' + out.length + ' clearanceViolations=' + clCount + ' holeViolations=' + hhCount);
