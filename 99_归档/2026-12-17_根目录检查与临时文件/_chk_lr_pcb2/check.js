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
const pcbs = docs.filter(x => x.head.docType === 'PCB');
const pcbDoc = pcbs.find(x => x.head.uuid === '000e899bbf339f4e');
const pcbRecs = pcbDoc.recs;
const fpByUuid = {};
for (const d of docs.filter(x => x.head.docType === 'FOOTPRINT')) fpByUuid[d.head.uuid] = d;
const out = [];
const log = (...a) => { out.push(a.join(' ')); };

// ---------- helpers ----------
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
// gap functions; shapes: {kind:'poly',pts} | {kind:'seg',a,b,w} | {kind:'circle',c,r}
function gap(s1, s2) {
  if (s1.kind === 'circle' && s2.kind === 'circle') return Math.hypot(s1.c[0] - s2.c[0], s1.c[1] - s2.c[1]) - s1.r - s2.r;
  if (s1.kind === 'circle' && s2.kind === 'seg') return ptSegDist(s1.c[0], s1.c[1], s2.a[0], s2.a[1], s2.b[0], s2.b[1]) - s1.r - s2.w / 2;
  if (s2.kind === 'circle' && s1.kind === 'seg') return gap(s2, s1);
  if (s1.kind === 'circle' && s2.kind === 'poly') return ptPolyDist(s1.c[0], s1.c[1], s2.pts) - s1.r;
  if (s2.kind === 'circle' && s1.kind === 'poly') return gap(s2, s1);
  if (s1.kind === 'seg' && s2.kind === 'seg') return segSegDist(s1.a, s1.b, s2.a, s2.b) - (s1.w + s2.w) / 2;
  if (s1.kind === 'seg' && s2.kind === 'poly') {
    // if segment fully inside poly or crosses edge => overlap
    if (pointInPoly(s1.a[0], s1.a[1], s2.pts) || pointInPoly(s1.b[0], s1.b[1], s2.pts)) return -1;
    for (const [e1, e2] of polyEdges(s2.pts)) if (segIntersect(s1.a, s1.b, e1, e2)) return -1;
    let m = Infinity; for (const [e1, e2] of polyEdges(s2.pts)) m = Math.min(m, segSegDist(s1.a, s1.b, e1, e2));
    return m - s1.w / 2;
  }
  if (s2.kind === 'seg' && s1.kind === 'poly') return gap(s2, s1);
  // poly-poly
  for (const p of s1.pts) if (pointInPoly(p[0], p[1], s2.pts)) return -1;
  for (const p of s2.pts) if (pointInPoly(p[0], p[1], s1.pts)) return -1;
  let m = Infinity;
  for (const [a, b] of polyEdges(s1.pts)) for (const [c, d] of polyEdges(s2.pts)) {
    if (segIntersect(a, b, c, d)) return -1;
    m = Math.min(m, segSegDist(a, b, c, d));
  }
  return m;
}

// ---------- build geometry ----------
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

const items = []; // copper items
const holes = []; // drill holes (center, r)
let itemSeq = 0;
function padShapeFromDef(def, cx, cy, ang) {
  const t = def.padType;
  if (t === 'ELLIPSE' || t === 'OVAL' || t === 'CIRCLE') {
    const rx = def.width / 2, ry = def.height / 2; const pts = [];
    const N = 32;
    for (let i = 0; i < N; i++) { const th = 2 * Math.PI * i / N; const [dx, dy] = rot(rx * Math.cos(th), ry * Math.sin(th), ang); pts.push([cx + dx, cy + dy]); }
    return { kind: 'poly', pts };
  }
  // RECT / ROUNDRECT / others -> rectangle
  const hw = def.width / 2, hh = def.height / 2;
  const pts = [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]].map(([x, y]) => { const [dx, dy] = rot(x, y, ang); return [cx + dx, cy + dy]; });
  return { kind: 'poly', pts };
}
for (const c of comps) {
  const fp = fpByUuid[c.footprint];
  if (!fp) { log('MISSING FP', c.designator, c.footprint); continue; }
  for (const r of fp.recs.filter(r => r.h.type === 'PAD')) {
    const p = r.d;
    const net = padNet[c.id + '|' + p.num + '|' + r.h.id] || '';
    const [dx, dy] = rot(p.centerX, p.centerY, c.angle);
    const px = c.x + dx, py = c.y + dy;
    const effAng = c.angle + (p.padAngle || 0);
    const shape = padShapeFromDef(p.defaultPad, px, py, effAng);
    const layers = p.layerId === 12 ? [1, 2] : (c.layerId === 2 ? [p.layerId === 1 ? 2 : p.layerId] : [p.layerId]);
    let hole = p.hole && p.hole.width > 0 ? { x: px, y: py, r: Math.max(p.hole.width, p.hole.height) / 2, plated: p.plated, padNet: net, what: `${c.designator}.${p.num}` } : null;
    if (hole) holes.push(hole);
    items.push({ idx: itemSeq++, type: 'PAD', label: `${c.designator}.${p.num}(${c.deviceName})`, net, layers, shape, x: px, y: py, padInfo: p, comp: c });
  }
}
function parsePathPoly(pathArr) {
  // pathArr: [x,y,"L", x,y,x,y,...]  or [[...],[...]] subpaths
  let p = pathArr;
  if (Array.isArray(p[0])) p = p[0]; // first subpath
  if (!Array.isArray(p)) return null;
  const pts = [];
  let i = 0; pts.push([p[0], p[1]]); i = 2;
  while (i < p.length) {
    if (p[i] === 'L') { i++; while (i + 1 < p.length) { pts.push([p[i], p[i + 1]]); i += 2; } }
    else if (p[i] === 'C') { i += 7; } // skip curve control points roughly? not expected in copper fills
    else i++;
  }
  return pts;
}
for (const r of pcbRecs) {
  const d = r.d;
  if (r.h.type === 'LINE') {
    const net = d.netName || '';
    items.push({ idx: itemSeq++, type: 'LINE', label: `LINE#${r.h.id.slice(0,6)}(${net},${d.width})`, net, layers: [d.layerId], shape: { kind: 'seg', a: [d.startX, d.startY], b: [d.endX, d.endY], w: d.width }, x: (d.startX + d.endX) / 2, y: (d.startY + d.endY) / 2 });
  } else if (r.h.type === 'VIA') {
    const net = d.netName || '';
    items.push({ idx: itemSeq++, type: 'VIA', label: `VIA(${net})@${d.centerX},${d.centerY}`, net, layers: [1, 2], shape: { kind: 'circle', c: [d.centerX, d.centerY], r: d.viaDiameter / 2 }, x: d.centerX, y: d.centerY });
    holes.push({ x: d.centerX, y: d.centerY, r: d.holeDiameter / 2, plated: true, padNet: net, what: 'VIA' });
  } else if (r.h.type === 'FILL') {
    const net = d.netName || '';
    let pts;
    if (Array.isArray(d.path) && Array.isArray(d.path[0]) && d.path[0][0] === 'CIRCLE') {
      const [, cx, cy, rad] = d.path[0]; pts = [];
      for (let k = 0; k < 24; k++) pts.push([cx + rad * Math.cos(2 * Math.PI * k / 24), cy + rad * Math.sin(2 * Math.PI * k / 24)]);
    } else {
      pts = [];
      let p = d.path; if (Array.isArray(p[0])) p = p[0];
      if (p) { pts.push([p[0], p[1]]); let i = 2; while (i < p.length) { if (p[i] === 'L') { i++; while (i + 1 < p.length) { pts.push([p[i], p[i + 1]]); i += 2; } } else if (p[i] === 'C') { i += 7; } else i++; } }
    }
    if (pts.length >= 3) items.push({ idx: itemSeq++, type: 'FILL', label: `FILL#${r.h.id.slice(0,6)}(${net})`, net, layers: [d.layerId], shape: { kind: 'poly', pts }, x: pts[0][0], y: pts[0][1] });
  } else if (r.h.type === 'PAD') {
    // board-level holes (mounting holes)
    if (d.hole && d.hole.width > 0) holes.push({ x: d.centerX, y: d.centerY, r: Math.max(d.hole.width, d.hole.height) / 2, plated: d.plated, padNet: d.netName || '', what: d.num });
    if (d.defaultPad && d.layerId === 12 && d.plated) {
      items.push({ idx: itemSeq++, type: 'PAD', label: `PAD.${d.num}`, net: d.netName || '', layers: [1, 2], shape: padShapeFromDef(d.defaultPad, d.centerX, d.centerY, d.padAngle || 0), x: d.centerX, y: d.centerY });
    }
  }
}
log('total copper items:', items.length, 'holes:', holes.length);
const typeCount = {}; for (const it of items) { const k = it.type + ':' + (it.net || '<none>'); typeCount[it.type] = typeCount[it.type] || {}; }
log('item types', JSON.stringify(items.reduce((a, it) => (a[it.type] = (a[it.type] || 0) + 1, a), {})));
log('lines layers', JSON.stringify(items.filter(i => i.type === 'LINE').reduce((a, it) => (a[it.layers[0]] = (a[it.layers[0]] || 0) + 1, a), {})));
log('fills layers', JSON.stringify(items.filter(i => i.type === 'FILL').reduce((a, it) => (a[it.layers[0]] = (a[it.layers[0]] || 0) + 1, a), {})));
log('pads layers', JSON.stringify(items.filter(i => i.type === 'PAD').reduce((a, it) => (a[it.layers.join('+')] = (a[it.layers.join('+')] || 0) + 1, a), {})));

// ---------- connectivity per net ----------
// pour: GND layer 2 polygon outline (dynamic pour assumed to fill; treat as connecting all GND copper on layer 2 within outline and TH/via)
const pour = pcbRecs.find(r => r.h.type === 'POUR');
const pourOutline = pour ? (() => { const p = pour.d.path[0]; const pts = [[p[0], p[1]]]; let i = 2; while (i < p.length) { if (p[i] === 'L') { i++; while (i + 1 < p.length) { pts.push([p[i], p[i + 1]]); i += 2; } } else i++; } return { net: pour.d.netName, layer: pour.d.layerId, pts }; })() : null;
log('pour outline', JSON.stringify(pourOutline));

const nets = {};
for (const it of items) { (nets[it.net] = nets[it.net] || []).push(it); }
log('nets with items:', Object.keys(nets).length, ' total NET decls:', pcbRecs.filter(r => r.h.type === 'NET').length);

function buildConnectivity(netName, list, usePour) {
  const arr = list.slice();
  if (usePour && pourOutline && pourOutline.net === netName) {
    arr.push({ idx: -1, type: 'POUR', label: `POUR(${netName})`, net: netName, layers: [pourOutline.layer], shape: { kind: 'poly', pts: pourOutline.pts }, x: 0, y: 0 });
  }
  const n = arr.length; const parent = Array.from({ length: n }, (_, i) => i);
  const find = i => parent[i] === i ? i : (parent[i] = find(parent[i]));
  const uni = (i, j) => { const a = find(i), b = find(j); if (a !== b) parent[a] = b; };
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const A = arr[i], B = arr[j];
    if (!A.layers.some(l => B.layers.includes(l))) continue;
    if (A.type === 'POUR' || B.type === 'POUR') {
      // pour is a dynamic fill: assume it connects to same-net copper on layer 2 that lies within outline; plus TH/via
      const other = A.type === 'POUR' ? B : A;
      const pourLayer = pourOutline.layer;
      if (other.layers.includes(pourLayer)) {
        // check any representative point inside outline (approx using shape bbox center / first point)
        const p = other.shape.kind === 'poly' ? other.shape.pts[0] : (other.shape.kind === 'seg' ? other.shape.a : other.shape.c);
        if (pointInPoly(p[0], p[1], pourOutline.pts)) { uni(i, j); continue; }
      }
    }
    const g = gap(A.shape, B.shape);
    if (g <= EPS) uni(i, j);
  }
  return { arr, find };
}

// per net report
const netReport = [];
for (const netName of Object.keys(nets)) {
  const list = nets[netName];
  const pads = list.filter(i => i.type === 'PAD');
  const lines = list.filter(i => i.type === 'LINE');
  const vias = list.filter(i => i.type === 'VIA');
  const fills = list.filter(i => i.type === 'FILL');
  const res0 = buildConnectivity(netName, list, false);
  const groups0 = new Map();
  res0.arr.forEach((it, i) => { const r = res0.find(i); if (!groups0.has(r)) groups0.set(r, []); groups0.get(r).push(it); });
  // pads per group
  const isoPads = [];
  const groupsInfo = [];
  for (const g of groups0.values()) {
    const gp = g.filter(x => x.type === 'PAD');
    const other = g.filter(x => x.type !== 'PAD');
    groupsInfo.push({ pads: gp.map(p => p.label), others: other.length, types: other.reduce((a, o) => (a[o.type] = (a[o.type] || 0) + 1, a), {}) });
    if (gp.length > 0 && g.length === gp.length && gp.length < pads.length) { /* pads only group not connected to rest */ }
  }
  // A pad is isolated if its connected component contains no other pad and no lines/vias/fills? Actually if component contains only pads: all pads in it; if net has other pads not in this component, then disconnected.
  let disconnected = [];
  for (const g of groups0.values()) {
    const gp = g.filter(x => x.type === 'PAD');
    if (gp.length < pads.length) {
      // this component is separate from other pads
      disconnected.push({ pads: gp.map(p => p.label), types: g.filter(x => x.type !== 'PAD').reduce((a, o) => (a[o.type] = (a[o.type] || 0) + 1, a), {}), sample: g.slice(0, 3).map(x => x.label) });
    }
  }
  // with pour check for GND
  let pourConn = null;
  if (netName === 'GND' && pourOutline) {
    const res1 = buildConnectivity(netName, list, true);
    const groups1 = new Map();
    res1.arr.forEach((it, i) => { const r = res1.find(i); if (!groups1.has(r)) groups1.set(r, []); groups1.get(r).push(it); });
    pourConn = { groups: groups1.size };
    // pads not connected to pour
    const pourIdx = res1.arr.findIndex(x => x.type === 'POUR');
    const pourRoot = res1.find(pourIdx);
    const notWithPour = [];
    res1.arr.forEach((it, i) => { if (it.type === 'PAD' && res1.find(i) !== pourRoot) notWithPour.push(it.label); });
    pourConn.notWithPour = notWithPour;
  }
  netReport.push({ netName, pads: pads.length, lines: lines.length, vias: vias.length, fills: fills.length, groups: groups0.size, disconnected, pourConn, groupsInfo });
}
// print nets with issues
log('\n===== CONNECTIVITY ISSUES (without pour) =====');
for (const r of netReport) {
  if (r.disconnected.length) {
    log(`NET ${r.netName}: pads=${r.pads} lines=${r.lines} vias=${r.vias} fills=${r.fills} groups=${r.groups}`);
    for (const d of r.disconnected) log('   SEPARATE GROUP pads=[' + d.pads.join(',') + '] copper=' + JSON.stringify(d.types));
  }
}
log('\n===== GND POUR CONNECTIVITY =====');
const gnd = netReport.find(r => r.netName === 'GND');
if (gnd && gnd.pourConn) log('GND groups with pour:', JSON.stringify(gnd.pourConn));
log('\n===== NET SUMMARY (all) =====');
for (const r of netReport.sort((a, b) => a.netName.localeCompare(b.netName))) log(`${r.netName}\tpads=${r.pads}\tlines=${r.lines}\tvias=${r.vias}\tfills=${r.fills}\tgroups=${r.groups}`);

// nets declared but no copper items
const declNets = pcbRecs.filter(r => r.h.type === 'NET').map(r => JSON.parse(r.h.id)[1]);
const noCopper = declNets.filter(n => n && !nets[n]);
log('\nDECLARED NETS WITHOUT COPPER:', JSON.stringify(noCopper));
// pads with empty net
const noNetPads = items.filter(i => i.type === 'PAD' && !i.net).map(i => i.label);
log('PADS WITH NO NET:', JSON.stringify(noNetPads));

fs.writeFileSync(path.join(dir, 'report_conn.txt'), out.join('\n'), 'utf8');
console.log(out.filter(x => !x.startsWith('NET ') && !x.startsWith('DECL') ).slice(0, 200).join('\n'));
console.log('REPORT WRITTEN', out.length, 'lines');
