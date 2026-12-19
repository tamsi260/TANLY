const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_lr_pcb2';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;const h=JSON.parse(L.slice(0,i));const ds=L.slice(i+2).replace(/\|\s*$/,'');let d;try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
const pcb=docs.find(x=>x.head.docType==='PCB'&&x.head.uuid==='000e899bbf339f4e').recs;
const fp={};for(const d of docs.filter(x=>x.head.docType==='FOOTPRINT'))fp[d.head.uuid]=d;
const attrs={};for(const r of pcb.filter(r=>r.h.type==='ATTR')){(attrs[r.d.parentId]=attrs[r.d.parentId]||[]).push(r.d)}
const comps=pcb.filter(r=>r.h.type==='COMPONENT').map(r=>{const at=attrs[r.h.id]||[];const g=k=>{const a=at.find(x=>x.key===k);return a?a.value:null};return{id:r.h.id,des:g('Designator'),fpid:g('Footprint')}});
const padNet={};for(const r of pcb.filter(r=>r.h.type==='PAD_NET')){const arr=JSON.parse(r.h.id);padNet[arr[1]+'|'+arr[2]+'|'+arr[3]]=r.d.padNet}
const out=[];
function dump(des){const c=comps.find(x=>x.des===des);if(!c)return;const f=fp[c.fpid];const pads=f.recs.filter(r=>r.h.type==='PAD').map(r=>({num:r.d.num,net:padNet[c.id+'|'+r.d.num+'|'+r.h.id]||''}));out.push(des+': '+pads.map(p=>p.num+'='+(p.net||'-')).join(' '))}
for(const d of process.argv.slice(2))dump(d);
console.log(out.join('\n'));
