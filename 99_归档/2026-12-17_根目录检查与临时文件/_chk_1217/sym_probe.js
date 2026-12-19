const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_1217';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;const h=JSON.parse(L.slice(0,i));const ds=L.slice(i+2).replace(/\|\s*$/,'');let d;try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
const syms=docs.filter(x=>x.head.docType==='SYMBOL'); const m={}; for(const y of syms) m[y.head.uuid]=y;
function show(uuid){const y=m[uuid]; if(!y){console.log('none',uuid);return} const types={}; for(const r of y.recs){const t=r.h.type; types[t]=(types[t]||0)+1; if(t==='PIN' && (types[t]<=2)) console.log(JSON.stringify(r.d).slice(0,300));} console.log(uuid,JSON.stringify(types)); }
show('afcae1af20734edd'); show('d07130cf53640da7'); show('fc24188bb64b191b'); show('bea8e1e6a05b767c'); show('513c7688a9cbb63e');
console.log('sample head of a symbol:'); const y=syms[0]; console.log(y.head);
console.log('first recs:'); for(const r of y.recs.slice(0,8)) console.log(r.h.type, JSON.stringify(r.d).slice(0,260));
