const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_1217';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;const h=JSON.parse(L.slice(0,i));const ds=L.slice(i+2).replace(/\|\s*$/,'');let d;try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
console.log('docs',docs.length);
for(const d of docs){const h=d.head;console.log(h.docType,'uuid='+h.uuid,'title='+(h.title||''),'recs='+d.recs.length)}
