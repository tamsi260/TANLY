const fs=require('fs');
const dir='E:/比赛/挑战杯/_chk_1217';
const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));
const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;
for(const L of s.split(/\r?\n/)){ if(!L)continue; const i=L.indexOf('||'); if(i<0)continue; let h,d; try{h=JSON.parse(L.slice(0,i));}catch(e){continue;} const ds=L.slice(i+2).replace(/\|\s*$/,''); try{d=JSON.parse(ds)}catch(e){d=ds} if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)} else if(cur) cur.recs.push({h,d}); }
const page=docs.find(x=>x.head.docType==='SCH_PAGE' && x.head.uuid==='81f817f4de4c638f');
const symMap={}; for(const y of docs.filter(x=>x.head.docType==='SYMBOL')) symMap[y.head.uuid]=y;
function symbolPins(symUuid){ const y=symMap[symUuid]; const attrs={}; for(const r of y.recs.filter(r=>r.h.type==='ATTR'&&r.d)){(attrs[r.d.parentId]=attrs[r.d.parentId]||[]).push(r.d)} const out=[]; for(const p of y.recs.filter(r=>r.h.type==='PIN')){ const at=attrs[p.h.id]||[]; out.push({partId:p.d.partId, num:(at.find(a=>a.key==='Pin Number')||{}).value, nm:(at.find(a=>a.key==='Pin Name')||{}).value, x:p.d.x, y:p.d.y}); } return out; }
const attrsByParent={}; for(const r of page.recs.filter(r=>r.h.type==='ATTR'&&r.d)){(attrsByParent[r.d.parentId]=attrsByParent[r.d.parentId]||[]).push(r.d)}
const comps=page.recs.filter(r=>r.h.type==='COMPONENT').map(c=>{const at=attrsByParent[c.h.id]||[]; const g=k=>{const a=at.find(x=>x.key===k);return a?a.value:null}; return {id:c.h.id, des:g('Designator'), partId:c.d.partId, sym:g('Symbol'), x:c.d.x, y:c.d.y, rot:c.d.rotation||0};});
const wireById={}; for(const w of page.recs.filter(r=>r.h.type==='WIRE')) wireById[w.h.id]={id:w.h.id,segs:[],net:null};
for(const r of page.recs.filter(r=>r.h.type==='LINE'&&r.d)){ const wb=wireById[r.d.lineGroup]; if(wb) wb.segs.push([r.d.startX,r.d.startY,r.d.endX,r.d.endY]); }
for(const r of page.recs.filter(r=>r.h.type==='ATTR'&&r.d&&r.d.key==='NET')){ const wb=wireById[r.d.parentId]; if(wb) wb.net=r.d.value; }
const wires=Object.values(wireById).filter(w=>w.segs.length);
// nodes: 0..W-1 wires; then pins
const pins=[];
function rot(px,py,deg){ const a=deg*Math.PI/180,c=Math.cos(a),sn=Math.sin(a); return [px*c-py*sn, px*sn+py*c]; }
for(const c of comps){ for(const p of symbolPins(c.sym).filter(p=>p.partId===c.partId)){ const [ux,uy]=rot(p.x,p.y,c.rot); pins.push({comp:c.des, num:p.num, name:p.nm, x:c.x+ux, y:c.y+uy}); } }
const N=wires.length+pins.length; const par=[...Array(N).keys()]; const find=a=>{while(par[a]!==a){par[a]=par[par[a]];a=par[a];}return a;}; const uni=(a,b)=>{a=find(a);b=find(b);if(a!==b)par[a]=b;};
function distSeg(px,py,x1,y1,x2,y2){ const dx=x2-x1,dy=y2-y1; const L2=dx*dx+dy*dy; if(L2===0) return Math.hypot(px-x1,py-y1); let t=((px-x1)*dx+(py-y1)*dy)/L2; t=Math.max(0,Math.min(1,t)); return Math.hypot(px-(x1+t*dx), py-(y1+t*dy)); }
// wire-wire: shared endpoints / touching
const wpt=(w)=>w.segs.flatMap(s=>[[s[0],s[1]],[s[2],s[3]]]);
for(let i=0;i<wires.length;i++){ for(let j=i+1;j<wires.length;j++){ let touch=false; for(const p of wpt(wires[i])){ for(const sg of wires[j].segs){ if(distSeg(p[0],p[1],sg[0],sg[1],sg[2],sg[3])<0.05){touch=true;break;} } if(touch)break; } if(!touch){ for(const p of wpt(wires[j])){ for(const sg of wires[i].segs){ if(distSeg(p[0],p[1],sg[0],sg[1],sg[2],sg[3])<0.05){touch=true;break;} } if(touch)break; } } if(touch) uni(i,j); } }
// pins to wires
for(let k=0;k<pins.length;k++){ const p=pins[k]; let hit=false; for(let i=0;i<wires.length;i++){ for(const sg of wires[i].segs){ if(distSeg(p.x,p.y,sg[0],sg[1],sg[2],sg[3])<0.6){ uni(wires.length+k,i); hit=true; break; } } if(hit) break; } }
// same net name union
const netFirst={}; for(let i=0;i<wires.length;i++){ const n=wires[i].net; if(!n) continue; if(netFirst[n]!==undefined) uni(i,netFirst[n]); else netFirst[n]=i; }
// pin-pin coincident
for(let i=0;i<pins.length;i++) for(let j=i+1;j<pins.length;j++){ if(Math.hypot(pins[i].x-pins[j].x,pins[i].y-pins[j].y)<0.5) uni(wires.length+i,wires.length+j); }
// collect net names per root
const rootNet={}; for(let i=0;i<wires.length;i++){ if(wires[i].net){ const r=find(i); (rootNet[r]=rootNet[r]||new Set()).add(wires[i].net); } }
const pinNet={}; for(let k=0;k<pins.length;k++){ const r=find(wires.length+k); const set=rootNet[r]; let nn=null; if(set) nn=[...set].join('/'); pinNet[pins[k].comp+'.'+pins[k].num]=nn||null; pins[k].net=nn||null; }
// read PCB padnets
const pcb=docs.find(x=>x.head.docType==='PCB'&&x.head.uuid==='000e899bbf339f4e');
const fpMap={}; for(const d of docs.filter(x=>x.head.docType==='FOOTPRINT')) fpMap[d.head.uuid]=d;
const pa={}; for(const r of pcb.recs.filter(r=>r.h.type==='ATTR'&&r.d)){(pa[r.d.parentId]=pa[r.d.parentId]||[]).push(r.d)}
const pcbComps={}; for(const r of pcb.recs.filter(r=>r.h.type==='COMPONENT')){ const at=pa[r.h.id]||[]; const g=k=>{const a=at.find(x=>x.key===k);return a?a.value:null}; pcbComps[r.h.id]={des:g('Designator'), fp:g('Footprint')}; }
const padNet={}; for(const r of pcb.recs.filter(r=>r.h.type==='PAD_NET')){ const arr=JSON.parse(r.h.id); const c=pcbComps[arr[1]]; if(!c) continue; const fp=fpMap[c.fp]; if(!fp) continue; const pad=fp.recs.find(x=>x.h.type==='PAD'&&x.h.id===arr[2]); const num=pad?pad.d.padNumber:arr[2]; padNet[c.des+'.'+num]=r.d.padNet; }
// compare
let mismatch=[]; let ok=0;
const desSet=new Set([...Object.keys(pinNet).map(k=>k.split('.')[0]), ...Object.keys(padNet).map(k=>k.split('.')[0])]);
for(const k of Object.keys(pinNet)){ const a=pinNet[k]||null, b=padNet[k]||null; if((a||'')===(b||'')) ok++; else mismatch.push(k+': sch='+(a||'(none)')+' pcb='+(b||'(none)')); }
for(const k of Object.keys(padNet)){ if(!(k in pinNet)) mismatch.push(k+': pcb-only='+(padNet[k]||'(none)')); }
console.log('pins sch',Object.keys(pinNet).length,'pcb',Object.keys(padNet).length,'match',ok,'mismatch',mismatch.length);
console.log('=== MISMATCHES ==='); for(const m of mismatch) console.log(m);
console.log('=== J_MCU_R SCH NETS ===');
for(let i=1;i<=20;i++) console.log('J_MCU_R.'+i, pinNet['J_MCU_R.'+i]||'(none)');
console.log('=== J_MCU_L SCH NETS ===');
for(let i=1;i<=20;i++) console.log('J_MCU_L.'+i, pinNet['J_MCU_L.'+i]||'(none)');
fs.writeFileSync(dir+'/sch_net_compare.txt', 'pins sch '+Object.keys(pinNet).length+' pcb '+Object.keys(padNet).length+' match '+ok+' mismatch '+mismatch.length+'\n'+mismatch.join('\n'));
