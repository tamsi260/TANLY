const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_1217';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;let h,d;try{h=JSON.parse(L.slice(0,i));}catch(e){continue}const ds=L.slice(i+2).replace(/\|\s*$/,'');try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
const page=docs.find(x=>x.head.docType==='SCH_PAGE'&&x.head.uuid==='81f817f4de4c638f');
const wireById={}; for(const w of page.recs.filter(r=>r.h.type==='WIRE')) wireById[w.h.id]={id:w.h.id,segs:[],net:null};
for(const r of page.recs.filter(r=>r.h.type==='LINE'&&r.d)){const wb=wireById[r.d.lineGroup]; if(wb) wb.segs.push([r.d.startX,r.d.startY,r.d.endX,r.d.endY]);}
for(const r of page.recs.filter(r=>r.h.type==='ATTR'&&r.d&&r.d.key==='NET')){const wb=wireById[r.d.parentId]; if(wb) wb.net=r.d.value;}
for(const net of ['CH340_RXD','CH340_V3','CH340_TXD']){ console.log('===',net); for(const w of Object.values(wireById)) if(w.net===net) console.log(JSON.stringify(w.segs)); }
console.log('=== R net in epru'); let n=0; const lines=s.split(/\r?\n/); for(let i=0;i<lines.length;i++){ const L=lines[i]; if(/\\"value\\":\\"R\\"|\\"netName\\":\\"R\\"|\\"NET\\",\\"R\\"/.test(L)){ n++; if(n<15) console.log(i,L.slice(0,300)); } } console.log('count',n);
console.log('=== PCB net list names'); const pcb=docs.find(x=>x.head.docType==='PCB'&&x.head.uuid==='000e899bbf339f4e'); for(const r of pcb.recs.filter(r=>r.h.type==='NET')){ try{const a=JSON.parse(r.h.id); if(a[1]==='R'||a[1].includes('CH340')) console.log(a)}catch(e){} }
