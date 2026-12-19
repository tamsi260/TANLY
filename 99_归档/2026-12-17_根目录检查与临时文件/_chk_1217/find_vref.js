const fs=require('fs');
const dir='E:/比赛/挑战杯/_chk_1217';
const epru=fs.readdirSync(dir).find(f=>f.endsWith('.epru'));
const lines=fs.readFileSync(dir+'/'+epru,'utf8').split(/\r?\n/);
for(const term of ['VREF_4','VREF_']){ let n=0; console.log('===',term);
 for(let i=0;i<lines.length;i++){ if(lines[i].includes(term)){ n++; if(n<=40) console.log(i, lines[i].slice(0,240)); } }
 console.log('total',n);
}
