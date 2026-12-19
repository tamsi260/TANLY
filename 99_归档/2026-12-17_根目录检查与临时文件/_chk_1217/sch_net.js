const fs=require('fs');
const dir='E:/比赛/挑战杯/_chk_1217';
const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));
const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;
for(const L of s.split(/\r?\n/)){ if(!L)continue; const i=L.indexOf('||'); if(i<0)continue; let h,d; try{h=JSON.parse(L.slice(0,i));}catch(e){continue;} const ds=L.slice(i+2).replace(/\|\s*$/,''); try{d=JSON.parse(ds)}catch(e){d=ds} if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)} else if(cur) cur.recs.push({h,d}); }
const page=docs.find(x=>x.head.docType==='SCH_PAGE' && x.head.uuid==='81f817f4de4c638f');
const symMap={}; for(const y of docs.filter(x=>x.head.docType==='SYMBOL')) symMap[y.head.uuid]=y;
// map symbol pins by partId
function symbolPins(symUuid){
  const y=symMap[symUuid]; const out=[];
  const pins=y.recs.filter(r=>r.h.type==='PIN');
  const attrs={}; for(const r of y.recs.filter(r=>r.h.type==='ATTR')){ (attrs[r.d.parentId]=attrs[r.d.parentId]||[]).push(r.d); }
  for(const p of pins){
    const id=p.h.id; const at=attrs[id]||[];
    const num=(at.find(a=>a.key==='Pin Number')||{}).value;
    const nm=(at.find(a=>a.key==='Pin Name')||{}).value;
    out.push({partId:p.d.partId, num, nm, x:p.d.x, y:p.d.y});
  }
  return out;
}
const compRecs=page.recs.filter(r=>r.h.type==='COMPONENT');
const attrsByParent={}; for(const r of page.recs.filter(r=>r.h.type==='ATTR')){(attrsByParent[r.d.parentId]=attrsByParent[r.d.parentId]||[]).push(r.d)}
const comps=compRecs.map(c=>{const at=attrsByParent[c.h.id]||[]; const g=k=>{const a=at.find(x=>x.key===k);return a?a.value:null}; return {id:c.h.id, designator:g('Designator'), partId:c.d.partId, sym:g('Symbol'), x:c.d.x, y:c.d.y, rot:c.d.rotation||0, mirror:!!c.d.isMirror};});
// wires
const wireRecs=page.recs.filter(r=>r.h.type==='WIRE');
const wires=[]; const wireById={};
for(const w of wireRecs){ const wobj={id:w.h.id, segs:[], net:null}; wireById[w.h.id]=wobj; wires.push(wobj); }
for(const r of page.recs.filter(r=>r.h.type==='LINE')){ if(!r.d) continue; const wg=r.d.lineGroup; if(wg && wireById[wg]) wireById[wg].segs.push([r.d.startX,r.d.startY,r.d.endX,r.d.endY]); }
for(const r of page.recs.filter(r=>r.h.type==='ATTR' && r.d && r.d.key==='NET')){ const w=wireById[r.d.parentId]; if(w) w.net=r.d.value; }
console.log('wires',wires.length,'withSegs',wires.filter(w=>w.segs.length).length,'labeled',wires.filter(w=>w.net).length);
// pins per component with transforms; test conventions
function rotRect(px,py,deg,mode){ const a=deg*Math.PI/180,c=Math.cos(a),sn=Math.sin(a); if(mode===0){ // math CCW
  return [px*c-py*sn, px*sn+py*c]; } else if(mode===1){ // screen CW
  return [px*c+py*sn, -px*sn+py*c]; } else { // CCW with y down negated? 
  return [px*c+py*sn, px*sn-py*c]; } }
function buildTrans(mode, sx, sy){
  const list=[];
  for(const c of comps){
    if(!c.sym) continue;
    const all=symbolPins(c.sym);
    const ps=all.filter(p=>p.partId===c.partId);
    for(const p of ps){
      const [ux,uy]=rotRect(p.x,p.y,c.rot,mode);
      // mirror handling rough: if mirror, flip x before rotation (guess)
      list.push({comp:c.designator, num:p.num, name:p.nm, x:c.x+sx*ux, y:c.y+sy*uy});
    }
  }
  return list;
}
function distSeg(px,py,x1,y1,x2,y2){ const dx=x2-x1,dy=y2-y1; const L2=dx*dx+dy*dy; if(L2===0) return Math.hypot(px-x1,py-y1); let t=((px-x1)*dx+(py-y1)*dy)/L2; t=Math.max(0,Math.min(1,t)); return Math.hypot(px-(x1+t*dx), py-(y1+t*dy)); }
const allSegs=wires.flatMap(w=>w.segs);
function score(pins,tol){ let hit=0; for(const p of pins){ let ok=false; for(const sg of allSegs){ if(distSeg(p.x,p.y,sg[0],sg[1],sg[2],sg[3])<=tol){ok=true;break;} } if(ok) hit++; } return hit; }
let best=null;
for(const mode of [0,1,2]) for(const sx of [1,-1]) for(const sy of [1,-1]){
  const pins=buildTrans(mode,sx,sy); const sc=score(pins,0.6); if(!best||sc>best.sc) best={mode,sx,sy,sc,n:pins.length}; }
console.log('best transform',best);
// Also print a couple of component pins and nearest wire for best
const pins=buildTrans(best.mode,best.sx,best.sy);
console.log('total pins',pins.length,'hit',best.sc);
// dump unmatched pins first 20
let miss=[]; for(const p of pins){ let min=1e9; for(const sg of allSegs){ const d=distSeg(p.x,p.y,sg[0],sg[1],sg[2],sg[3]); if(d<min)min=d;} if(min>0.6) miss.push(p.comp+'.'+p.num+'@'+p.x.toFixed(1)+','+p.y.toFixed(1)+' d='+min.toFixed(2)); }
console.log('unmatched',miss.length, miss.slice(0,30).join(' | '));
// save for next step
fs.writeFileSync(dir+'/sch_pins_best.json', JSON.stringify({best,pins,wires},null,0));
