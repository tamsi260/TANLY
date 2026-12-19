const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_1217';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;let h,d;try{h=JSON.parse(L.slice(0,i));}catch(e){continue}const ds=L.slice(i+2).replace(/\|\s*$/,'');try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
const page=docs.find(x=>x.head.docType==='SCH_PAGE'&&x.head.uuid==='81f817f4de4c638f');
const wireById={}; for(const w of page.recs.filter(r=>r.h.type==='WIRE')) wireById[w.h.id]={id:w.h.id,segs:[],net:null};
for(const r of page.recs.filter(r=>r.h.type==='LINE'&&r.d)){const wb=wireById[r.d.lineGroup]; if(wb) wb.segs.push([r.d.startX,r.d.startY,r.d.endX,r.d.endY]);}
for(const r of page.recs.filter(r=>r.h.type==='ATTR'&&r.d&&r.d.key==='NET')){const wb=wireById[r.d.parentId]; if(wb) wb.net=r.d.value;}
console.log('--- wires near J_MCU_R pin3 (310,-495) ±20');
for(const w of Object.values(wireById)){ for(const sg of w.segs){ if(Math.min(sg[0],sg[2])<=335 && Math.max(sg[0],sg[2])>=290 && Math.min(sg[1],sg[3])<=-470 && Math.max(sg[1],sg[3])>=-520) console.log(w.net, JSON.stringify(sg)); } }
console.log('--- 5V wires all');
for(const w of Object.values(wireById)){ if(w.net==='5V') console.log(JSON.stringify(w.segs), w.id); }
console.log('--- J_MCU_R components nearby comps: J_MCU_R at 330,-420 pins x=310 y=-515..-325 step10; pin3 y=-495');
