const fs=require('fs');const dir='E:/比赛/挑战杯/_chk_lr_pcb2';const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));const s=fs.readFileSync(dir+'/'+epru,'utf8');
const docs=[];let cur=null;for(const L of s.split(/\r?\n/)){if(!L)continue;const i=L.indexOf('||');if(i<0)continue;const h=JSON.parse(L.slice(0,i));const ds=L.slice(i+2).replace(/\|\s*$/,'');let d;try{d=JSON.parse(ds)}catch(e){d=ds}if(h.type==='DOCHEAD'){cur={head:{...d,_h:h},recs:[]};docs.push(cur)}else if(cur)cur.recs.push({h,d})}
const pcb=docs.find(x=>x.head.docType==='PCB'&&x.head.uuid==='000e899bbf339f4e').recs;
const gndVias=pcb.filter(r=>r.h.type==='VIA'&&r.d.netName==='GND').map(r=>({x:r.d.centerX,y:r.d.centerY}));
const gndLines=pcb.filter(r=>r.h.type==='LINE'&&r.d.netName==='GND'&&r.d.layerId===1);
const rsCenters=[[3480,2730],[3480,2190],[3480,1650],[3480,1110],[4180,2510],[4180,1950],[4180,1390]];
rsCenters.forEach(([x,y],i)=>{const nearV=gndVias.filter(v=>Math.hypot(v.x-x,v.y-y)<180);const nearL=gndLines.filter(l=>Math.hypot(l.d.startX-x,l.d.startY-y)<160||Math.hypot(l.d.endX-x,l.d.endY-y)<160);console.log('RS'+(i+1),'GNDvias<180mil:',nearV.length,'lines<160mil:',nearL.length,nearL.map(l=>'w'+l.d.width+'('+l.d.startX+','+l.d.startY+')->('+l.d.endX+','+l.d.endY+')').join(' '))})
