const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_1217';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;let h,d;try{h=JSON.parse(L.slice(0,i));}catch(e){continue}const ds=L.slice(i+2).replace(/\|\s*$/,'');try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
const pcb=docs.find(x=>x.head.docType==='PCB'&&x.head.uuid==='000e899bbf339f4e');
for(const r of pcb.recs.filter(r=>r.h.type==='RULE')) console.log(r.h.id, JSON.stringify(r.d).slice(0,500));
const types={}; for(const r of pcb.recs){types[r.h.type]=(types[r.h.type]||0)+1} console.log(JSON.stringify(types));
