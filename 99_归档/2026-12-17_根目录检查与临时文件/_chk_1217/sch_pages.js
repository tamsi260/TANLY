const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_1217';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;const h=JSON.parse(L.slice(0,i));const ds=L.slice(i+2).replace(/\|\s*$/,'');let d;try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
for(const pg of docs.filter(x=>x.head.docType==='SCH_PAGE')){
  if(pg.recs.length<10) continue; console.log('PAGE',pg.head.uuid,'recs',pg.recs.length);
  const attrsByParent={}; for(const r of pg.recs.filter(r=>r.h.type==='ATTR')){(attrsByParent[r.d.parentId]=attrsByParent[r.d.parentId]||[]).push(r.d)}
  const comps=pg.recs.filter(r=>r.h.type==='COMPONENT');
  const des=comps.map(c=>{const at=attrsByParent[c.h.id]||[]; const g=k=>{const a=at.find(x=>x.key===k);return a?a.value:null}; return g('Designator')+'|'+c.d.partId});
  console.log('COMP COUNT',comps.length, des.join(', '));
  const wires=new Set(pg.recs.filter(r=>r.h.type==='WIRE').map(r=>r.h.id));
  const lineGroups=new Set(pg.recs.filter(r=>r.h.type==='LINE').map(r=>r.d.lineGroup).filter(Boolean));
  console.log('wires',wires.size,'lineGroups',lineGroups.size, 'lines',pg.recs.filter(r=>r.h.type==='LINE').length);
  console.log('other types:', [...new Set(pg.recs.map(r=>r.h.type))].join(','));
}
